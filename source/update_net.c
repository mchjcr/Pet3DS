#include <3ds.h>
#include "update.h"
#include "update_feed.h"
#include "storage.h"
#include "startup.h"
#include <mbedtls/ssl.h>
#include <mbedtls/ctr_drbg.h>
#include <mbedtls/entropy.h>
#include <mbedtls/x509_crt.h>
#include <mbedtls/sha256.h>
#include <mbedtls/platform_time.h>
#include <psa/crypto.h>
#include <mbedtls/psa_util.h>
#include <malloc.h>
#include <sys/stat.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include <unistd.h>
#include <errno.h>
#include <fcntl.h>
#include <sys/socket.h>
#include <sys/select.h>
#include <poll.h>
#include <time.h>
#include <mbedtls/error.h>
#include <netdb.h>
#include <ctype.h>

#define STAGE "sdmc:/3ds/Pet3DS/update/"
static char error[192];
static UpdateProgress callback;
static void *callbackContext;
static void *socBuffer;
static bool cancelled;
static unsigned responseStatus;
static bool romfsDetached;
bool updateRomfsDetached(void) { return romfsDetached; }
bool updateNetworkAvailable(void) {
    // Read the existing connection; never wait for or initiate Wi-Fi here.
    if (R_FAILED(acInit())) return false;
    u32 status = 0;
    Result result = ACU_GetStatus(&status);
    acExit();
    return R_SUCCEEDED(result) && status == 3;
}

mbedtls_ms_time_t mbedtls_ms_time(void) { return (mbedtls_ms_time_t)osGetTime(); }
int mbedtls_hardware_poll(void *context, unsigned char *output, size_t length, size_t *written) {
    (void)context;
    *written = 0;
    startupTrace("TLS: requesting secure random bytes from PS");
    if (R_FAILED(PS_GenerateRandomBytes(output, length))) return MBEDTLS_ERR_ENTROPY_SOURCE_FAILED;
    startupTrace("TLS: secure random bytes received");
    *written = length;
    return 0;
}
static char progressLabel[96] = "Connecting securely";
static uint32_t progressDone, progressTotal;
static bool progressPulse(void) {
    // Socket waits keep cancellation responsive without replacing the current
    // download stage and byte counts with a connection message.
    if (callback && !callback(callbackContext, progressLabel, progressDone, progressTotal)) cancelled = true;
    return !cancelled;
}
static bool progress(const char *label, uint32_t done, uint32_t total) {
    snprintf(progressLabel, sizeof(progressLabel), "%s", label);
    progressDone = done; progressTotal = total;
    return progressPulse();
}
static const char *fail(const char *message) {
    snprintf(error, sizeof(error), "%s", cancelled ? "Update cancelled. Your installed app was kept." : message);
    return error;
}
static char transportError[192];
static void transportFailure(const char *stage, int code) {
    snprintf(transportError, sizeof(transportError), "%s (code %d).", stage, code);
    startupTrace(transportError);
}
static uint64_t networkMilliseconds(void) {
#ifdef __3DS__
    return svcGetSystemTick() / (SYSCLOCK_ARM11 / 1000);
#else
    struct timespec now;
    clock_gettime(CLOCK_MONOTONIC, &now);
    return (uint64_t)now.tv_sec * 1000 + now.tv_nsec / 1000000;
#endif
}
static int socketWait(int fd, bool writing) {
    if (fd < 0) return MBEDTLS_ERR_SSL_INTERNAL_ERROR;
    uint64_t until = networkMilliseconds() + 15000;
    // 3dsDL polls with timeout zero, sleeping outside the shared SOC session.
    // Keep the socket nonblocking so TLS cannot stall cancellation either.
    struct pollfd state = {.fd = fd, .events = writing ? POLLOUT : POLLIN};
    while (!cancelled) {
        state.revents = 0;
        int result = poll(&state, 1, 0);
        if (result < 0 && errno != EINTR) {
            transportFailure("Socket polling failed", errno);
            return MBEDTLS_ERR_SSL_INTERNAL_ERROR;
        }
        if (result > 0) {
            if (state.revents & POLLNVAL) {
                transportFailure("Invalid network socket", EBADF);
                return MBEDTLS_ERR_SSL_INTERNAL_ERROR;
            }
            if (state.revents & (state.events | POLLHUP | POLLERR)) return 0;
        }
        if (networkMilliseconds() >= until) {
            transportFailure("Connection timed out", ETIMEDOUT);
            return MBEDTLS_ERR_SSL_TIMEOUT;
        }
        if (!progressPulse()) break;
#ifdef __3DS__
        svcSleepThread(1000000);
#else
        struct timespec pause = {0, 1000000};
        nanosleep(&pause, NULL);
#endif
    }
    return MBEDTLS_ERR_SSL_TIMEOUT;
}
static int tlsSend(void *context, const unsigned char *data, size_t size) {
    int fd = *(int *)context;
    while (!cancelled) {
        int waiting = socketWait(fd, true);
        if (waiting) return waiting;
        int n = send(fd, data, size, 0);
        if (n < 0 && (errno == EAGAIN || errno == EWOULDBLOCK || errno == EINTR)) continue;
        return n < 0 ? MBEDTLS_ERR_SSL_INTERNAL_ERROR : n;
    }
    return MBEDTLS_ERR_SSL_TIMEOUT;
}
static int tlsRead(void *context, unsigned char *data, size_t size) {
    int fd = *(int *)context;
    while (!cancelled) {
        int waiting = socketWait(fd, false);
        if (waiting) return waiting;
        int n = recv(fd, data, size, 0);
        if (n < 0 && (errno == EAGAIN || errno == EWOULDBLOCK || errno == EINTR)) continue;
        return n < 0 ? MBEDTLS_ERR_SSL_INTERNAL_ERROR : n;
    }
    return MBEDTLS_ERR_SSL_TIMEOUT;
}
static bool splitUrl(const char *url, char host[128], const char **path) {
    if (strncmp(url, "https://", 8) || strchr(url, '\r') || strchr(url, '\n')) return false;
    const char *slash = strchr(url + 8, '/');
    if (!slash || slash - (url + 8) >= 128) return false;
    memcpy(host, url + 8, slash - (url + 8)); host[slash - (url + 8)] = 0;
    if (strcmp(host, "github.com") && strcmp(host, "api.github.com") && strcmp(host, "release-assets.githubusercontent.com") &&
        strcmp(host, "objects.githubusercontent.com") && strcmp(host, "raw.githubusercontent.com")) return false;
    *path = slash;
    return true;
}
static int connectHost(const char *host) {
    struct addrinfo hints = {0}, *addresses = NULL;
    hints.ai_family = AF_INET; hints.ai_socktype = SOCK_STREAM;
    startupTrace("Network: resolving GitHub hostname");
    int resolved = getaddrinfo(host, "443", &hints, &addresses);
    if (resolved || !addresses) {
        transportFailure("Could not resolve GitHub. Check DNS/Wi-Fi", resolved);
        return -1;
    }
    startupTrace("Network: hostname resolved");
    int fd = -1;
    for (struct addrinfo *a = addresses; a; a = a->ai_next) {
        fd = socket(a->ai_family, a->ai_socktype, a->ai_protocol);
        if (fd < 0) { transportFailure("Could not create TCP socket", errno); continue; }
        // Match 3dsDL's measured New 3DS window, before TCP connects.
        // SOC clamps unsupported sizes; retain defaults if either request fails.
        int socketSize = UPDATE_SOCKET_BUFFER;
        setsockopt(fd, SOL_SOCKET, SO_RCVBUF, &socketSize, sizeof(socketSize));
        setsockopt(fd, SOL_SOCKET, SO_SNDBUF, &socketSize, sizeof(socketSize));
        int flags = fcntl(fd, F_GETFL, 0);
        if (flags < 0 || fcntl(fd, F_SETFL, flags | O_NONBLOCK) < 0) {
            transportFailure("Could not configure TCP socket", errno);
            close(fd); fd = -1; continue;
        }
        startupTrace("Network: starting nonblocking TCP connect");
        int result = connect(fd, a->ai_addr, a->ai_addrlen);
        if (result < 0 && errno != EINPROGRESS && errno != EWOULDBLOCK && errno != EALREADY) {
            transportFailure("Could not connect to GitHub", errno);
            close(fd); fd = -1; continue;
        }
        if (socketWait(fd, true)) { close(fd); fd = -1; continue; }
#ifndef __3DS__
        // devkitPro's 3DS libcurl (also used by 3dsDL) omits verifyconnect's
        // SO_ERROR check on this platform. SOC returns an unreliable native
        // -26 here even after readiness. Nonblocking TLS I/O validates the
        // connection, then required certificate verification validates GitHub.
        int pending = 0; socklen_t length = sizeof(pending);
        int queried = getsockopt(fd, SOL_SOCKET, SO_ERROR, &pending, &length);
        if (queried < 0 || pending) {
            transportFailure("TCP connection failed", queried < 0 ? errno : pending);
            close(fd); fd = -1; continue;
        }
#endif
        startupTrace("Network: TCP readiness confirmed");
        transportError[0] = 0;
        break;
    }
    freeaddrinfo(addresses);
    return fd;
}
static bool line(mbedtls_ssl_context *ssl, char *buffer, unsigned capacity) {
    for (unsigned n = 0; n + 1 < capacity; n++) {
        if (mbedtls_ssl_read(ssl, (unsigned char *)buffer + n, 1) != 1) return false;
        if (buffer[n] == '\n') { buffer[n + 1] = 0; return true; }
    }
    return false;
}
typedef struct {
    char current[4096], location[4096], request[4608], header[8192];
    unsigned char data[16384];
} TransferBuffers;

static bool readExact(mbedtls_ssl_context *ssl, unsigned char *data, unsigned size) {
    while (size) {
        int n = mbedtls_ssl_read(ssl, data, size);
        if (n <= 0) return false;
        data += n; size -= n;
    }
    return true;
}
static bool readBody(mbedtls_ssl_context *ssl, TransferBuffers *buffers, FILE *file,
                     char *memory, uint32_t limit, bool hasLength, uint32_t contentLength,
                     bool chunked, const UpdateAsset *expected, mbedtls_sha256_context *hash,
                     uint32_t *received) {
    uint32_t done = 0, chunkRemaining = 0;
    uint32_t lastTrace = 0;
    bool complete = false;
    while (!cancelled) {
        if (!progress(expected ? "Downloading update (B cancels)" : "Checking for updates (B cancels)",
                      done, hasLength ? contentLength : expected ? expected->size : 0)) break;
        if (chunked && !chunkRemaining) {
            if (!line(ssl, buffers->header, sizeof(buffers->header)) ||
                !isxdigit((unsigned char)buffers->header[0])) break;
            errno = 0;
            char *end;
            unsigned long size = strtoul(buffers->header, &end, 16);
            if (errno || end - buffers->header > 8 || (*end != '\r' && *end != '\n' && *end != ';') || size > limit - done) break;
            if (!size) {
                unsigned trailerBytes = 0;
                while (line(ssl, buffers->header, sizeof(buffers->header))) {
                    trailerBytes += strlen(buffers->header);
                    if (trailerBytes > 32768) break;
                    if (!strcmp(buffers->header, "\r\n")) { complete = true; break; }
                }
                break;
            }
            chunkRemaining = (uint32_t)size;
        }
        if (!chunked && hasLength && done == contentLength) { complete = true; break; }
        uint32_t wanted = chunked ? chunkRemaining : hasLength ? contentLength - done : limit - done;
        if (wanted > sizeof(buffers->data)) wanted = sizeof(buffers->data);
        if (!wanted) wanted = 1; // Probe an unknown-length response for EOF at the limit.
        int n = mbedtls_ssl_read(ssl, buffers->data, wanted);
        if (!chunked && !hasLength && (n == 0 || n == MBEDTLS_ERR_SSL_PEER_CLOSE_NOTIFY || n == MBEDTLS_ERR_SSL_CONN_EOF)) {
            complete = true; break;
        }
        if (n <= 0 || (uint32_t)n > limit - done) break;
        if (file && fwrite(buffers->data, 1, n, file) != (size_t)n) break;
        if (memory) memcpy(memory + done, buffers->data, n);
        if (mbedtls_sha256_update(hash, buffers->data, n)) break;
        done += n;
        if (expected && done - lastTrace >= 1024 * 1024) {
            char stage[96];
            snprintf(stage, sizeof(stage), "Download progress: %lu / %lu bytes",
                (unsigned long)done, (unsigned long)expected->size);
            startupTrace(stage); lastTrace = done;
        }
        if (chunked) {
            chunkRemaining -= n;
            if (!chunkRemaining) {
                unsigned char ending[2];
                if (!readExact(ssl, ending, 2) || ending[0] != '\r' || ending[1] != '\n') break;
            }
        }
    }
    *received = done;
    return complete && !cancelled;
}

static bool transfer(const char *url, FILE *file, uint32_t limit, const UpdateAsset *expected,
                     char *memory, uint32_t *received) {
    TransferBuffers *buffers = malloc(sizeof(*buffers));
    if (!buffers) return false;
    char *current = buffers->current;
    if (strlen(url) >= sizeof(buffers->current)) { free(buffers); return false; }
    strcpy(current, url);
    transportError[0] = 0;
    for (unsigned redirects = 0; redirects <= 5; redirects++) {
        char host[128]; const char *path;
        if (!splitUrl(current, host, &path) || !progress("Connecting securely", 0, 0)) {
            free(buffers); return false;
        }
        mbedtls_ssl_context ssl; mbedtls_ssl_config config;
        mbedtls_x509_crt roots; mbedtls_ctr_drbg_context rng; mbedtls_entropy_context entropy;
        mbedtls_ssl_init(&ssl); mbedtls_ssl_config_init(&config); mbedtls_x509_crt_init(&roots);
        mbedtls_ctr_drbg_init(&rng); mbedtls_entropy_init(&entropy);
        int fd = -1; bool ok = false, redirect = false;
        char *location = buffers->location;
        location[0] = 0;
        startupTrace("TLS: loading CA certificates");
        int tlsResult = mbedtls_x509_crt_parse_file(&roots, "romfs:/update/cacert.pem");
        if (tlsResult < 0) { transportFailure("Could not load TLS certificates", tlsResult); goto cleanup; }
        startupTrace("TLS: seeding random generator");
        if (mbedtls_ctr_drbg_seed(&rng, mbedtls_entropy_func, &entropy, (const unsigned char *)"Pet3DS-update", 13)) goto cleanup;
        startupTrace("TLS: configuring secure connection");
        if (mbedtls_ssl_config_defaults(&config, MBEDTLS_SSL_IS_CLIENT, MBEDTLS_SSL_TRANSPORT_STREAM, MBEDTLS_SSL_PRESET_DEFAULT)) goto cleanup;
        mbedtls_ssl_conf_authmode(&config, MBEDTLS_SSL_VERIFY_REQUIRED);
        mbedtls_ssl_conf_ca_chain(&config, &roots, NULL);
        mbedtls_ssl_conf_rng(&config, mbedtls_ctr_drbg_random, &rng);
        if (mbedtls_ssl_setup(&ssl, &config) || mbedtls_ssl_set_hostname(&ssl, host)) goto cleanup;
        startupTrace("Network: opening TCP connection");
        fd = connectHost(host);
        if (fd < 0) goto cleanup;
        mbedtls_ssl_set_bio(&ssl, &fd, tlsSend, tlsRead, NULL);
        startupTrace("TLS: starting verified handshake");
        do { tlsResult = mbedtls_ssl_handshake(&ssl); }
        while (!cancelled && (tlsResult == MBEDTLS_ERR_SSL_WANT_READ || tlsResult == MBEDTLS_ERR_SSL_WANT_WRITE));
        uint32_t verified = mbedtls_ssl_get_verify_result(&ssl);
        if (tlsResult || verified) {
            if (verified & (MBEDTLS_X509_BADCERT_EXPIRED | MBEDTLS_X509_BADCERT_FUTURE))
                transportFailure("Certificate date mismatch. Check console date", tlsResult);
            else transportFailure("TLS handshake failed", tlsResult);
            char detail[160];
            snprintf(detail, sizeof(detail), "TLS verification flags: 0x%08lx; console Unix time: %lld", (unsigned long)verified, (long long)time(NULL));
            startupTrace(detail);
            goto cleanup;
        }
        startupTrace("TLS: verified handshake complete");
        char *request = buffers->request;
        int size = snprintf(request, sizeof(buffers->request), "GET %s HTTP/1.1\r\nHost: %s\r\nUser-Agent: Pet3DS-Updater\r\nAccept: application/vnd.github+json\r\nAccept-Encoding: identity\r\nConnection: close\r\n\r\n", path, host);
        if (size < 0 || size >= (int)sizeof(buffers->request)) goto cleanup;
        for (int sent = 0; sent < size;) {
            int n = mbedtls_ssl_write(&ssl, (unsigned char *)request + sent, size - sent);
            if (n <= 0) goto cleanup;
            sent += n;
        }
        char *header = buffers->header;
        unsigned status = 0; uint32_t contentLength = 0; bool hasLength = false, chunked = false;
        if (!line(&ssl, header, sizeof(buffers->header)) || sscanf(header, "HTTP/%*s %u", &status) != 1) goto cleanup;
        responseStatus = status;
        unsigned headerBytes = 0;
        while (true) {
            if (!line(&ssl, header, sizeof(buffers->header))) goto cleanup;
            headerBytes += strlen(header);
            if (headerBytes > 32768) goto cleanup;
            if (!strcmp(header, "\r\n")) break;
            if (!strncasecmp(header, "Location: ", 10)) {
                size_t length = strcspn(header + 10, "\r\n");
                if (length >= sizeof(buffers->location)) goto cleanup;
                memcpy(location, header + 10, length); location[length] = 0;
            }
            if (!strncasecmp(header, "Content-Length: ", 16)) {
                char *end; unsigned long value = strtoul(header + 16, &end, 10);
                if (value > limit || end == header + 16 || (*end != '\r' && *end != '\n') ||
                    (hasLength && contentLength != value)) goto cleanup;
                contentLength = (uint32_t)value; hasLength = true;
            }
            if (!strncasecmp(header, "Transfer-Encoding:", 18)) {
                char *encoding = header + 18;
                while (*encoding == ' ' || *encoding == '\t') encoding++;
                if (strncasecmp(encoding, "chunked", 7) || (encoding[7] != '\r' && encoding[7] != '\n')) goto cleanup;
                chunked = true;
            }
            // Only identity content encoding; HTTP chunk framing is decoded below.
            if (!strncasecmp(header, "Content-Encoding:", 17) && !strstr(header, "identity")) goto cleanup;
        }
        if (status == 301 || status == 302 || status == 303 || status == 307 || status == 308) {
            if (!location[0] || !splitUrl(location, host, &path)) goto cleanup;
            redirect = true; goto cleanup;
        }
        if (status != 200 || (chunked && hasLength) ||
            (expected && hasLength && contentLength != expected->size)) goto cleanup;
        mbedtls_sha256_context hash;
        mbedtls_sha256_init(&hash); mbedtls_sha256_starts(&hash, 0);
        uint32_t done = 0;
        bool complete = readBody(&ssl, buffers, file, memory, limit, hasLength, contentLength, chunked, expected, &hash, &done);
        unsigned char digest[32]; char hex[65];
        mbedtls_sha256_finish(&hash, digest); mbedtls_sha256_free(&hash);
        for (unsigned i = 0; i < 32; i++) snprintf(hex + i * 2, 3, "%02x", digest[i]);
        ok = complete && done > 0 && (!expected || (done == expected->size && !strcmp(hex, expected->sha256)));
        if (ok && memory) memory[done] = 0;
        if (received) *received = done;
cleanup:
        if (fd >= 0) close(fd);
        mbedtls_ssl_free(&ssl); mbedtls_ssl_config_free(&config); mbedtls_x509_crt_free(&roots);
        mbedtls_ctr_drbg_free(&rng); mbedtls_entropy_free(&entropy);
        if (!redirect) { free(buffers); return ok; }
        strcpy(current, location);
    }
    free(buffers);
    return false;
}
static const char *networkStart(UpdateProgress fn, void *context) {
    callback = fn; callbackContext = context; cancelled = false; responseStatus = 0;
    snprintf(progressLabel, sizeof(progressLabel), "%s", "Connecting securely");
    progressDone = progressTotal = 0;
    startupTrace("Network: allocating SOC buffer");
    socBuffer = memalign(0x1000, 0x100000);
    if (!socBuffer) return fail("Not enough memory to check for updates.");
    startupTrace("Network: initializing SOC service");
    if (R_FAILED(socInit(socBuffer, 0x100000))) {
        free(socBuffer); socBuffer = NULL;
        return fail("Could not start networking. Enable Wi-Fi and try again.");
    }
    startupTrace("Network: SOC ready; initializing PS service");
    if (R_FAILED(psInit())) {
        socExit(); free(socBuffer); socBuffer = NULL;
        return fail("Could not initialize secure networking.");
    }
    startupTrace("Network: PS ready; initializing PSA crypto");
    if (psa_crypto_init() != PSA_SUCCESS) {
        psExit(); socExit(); free(socBuffer); socBuffer = NULL;
        return fail("Could not initialize TLS cryptography.");
    }
    startupTrace("Network: initialization complete");
    return NULL;
}
static void networkStop(void) { mbedtls_psa_crypto_free(); psExit(); socExit(); free(socBuffer); socBuffer = NULL; }
static bool download(const char *url, const char *path, const UpdateAsset *asset) {
    FILE *file = fopen(path, "wb");
    if (!file) return false;
    // Heap-backed stdio buffering batches small TLS records into SD writes.
    unsigned char *fileBuffer = malloc(UPDATE_FILE_BUFFER);
    if (fileBuffer) setvbuf(file, (char *)fileBuffer, _IOFBF, UPDATE_FILE_BUFFER);
    bool ok = transfer(url, file, asset->size, asset, NULL, NULL);
    if (ok) ok = progress("Verifying downloaded update", asset->size, asset->size);
    if (fflush(file) != 0 || ferror(file)) ok = false;
    if (fclose(file) != 0) ok = false;
    free(fileBuffer);
    if (!ok) remove(path);
    return ok;
}
static bool fileMagic(const char *path, const char *magic) {
    FILE *file = fopen(path, "rb");
    if (!file) return false;
    char header[4];
    bool ok = fread(header, 1, 4, file) == 4 && !memcmp(header, magic, 4);
    fclose(file);
    return ok;
}
static bool unpackProgress(void *context, const char *label, uint32_t done, uint32_t total) {
    (void)context;
    return progress(label, done, total);
}
static bool fetchExecutable(const UpdateRelease *release, bool homebrew, const char *staged) {
    const UpdateAsset *original = homebrew ? &release->launcher : &release->cia;
    bool lz4 = (homebrew ? release->launcherLz4.size : release->ciaLz4.size) != 0;
    const UpdateAsset *compressed = lz4 ? (homebrew ? &release->launcherLz4 : &release->ciaLz4) : homebrew ? &release->launcherGzip : &release->ciaGzip;
    const char *name = homebrew ? "Pet3DS-UI.3dsx" : "Pet3DS.cia";
    char url[256], packed[552];
    if (!compressed->size) {
        return updateDownloadUrl(url, sizeof(url), release, name) && download(url, staged, original);
    }
    snprintf(packed, sizeof(packed), "%s.%s", staged, lz4 ? "lz4" : "gz");
#ifdef PET3DS_STARTUP_TEST
    uint64_t started = networkMilliseconds(), downloaded = 0;
#endif
    bool ok = updateDownloadUrl(url, sizeof(url), release, lz4 ? (homebrew ? "Pet3DS-UI.3dsx.lz4" : "Pet3DS.cia.lz4") : (homebrew ? "Pet3DS-UI.3dsx.gz" : "Pet3DS.cia.gz")) &&
              download(url, packed, compressed);
    if (ok) {
#ifdef PET3DS_STARTUP_TEST
        downloaded = networkMilliseconds();
#endif
        startupTrace("Update: compressed download verified; decompressing to SD");
        ok = (lz4 ? updateUnpackLz4 : updateUnpackGzip)(packed, staged, compressed, original, unpackProgress, NULL);
        startupTrace(ok ? "Update: decompressed executable verified" : "Update: decompression verification failed");
#ifdef PET3DS_STARTUP_TEST
        char timing[128];
        snprintf(timing, sizeof(timing), "Update %s: download %llu ms; unpack %llu ms; %lu -> %lu bytes", lz4 ? "lz4" : "gzip",
            (unsigned long long)(downloaded - started), (unsigned long long)(networkMilliseconds() - downloaded),
            (unsigned long)compressed->size, (unsigned long)original->size);
        startupTrace(timing);
#endif
    }
    remove(packed);
    if (!ok) remove(staged);
    return ok;
}
const char *updateCheck(UpdateRelease *release, UpdateProgress fn, void *context) {
    const char *result = networkStart(fn, context);
    if (result) return result;
    char *text = malloc(65537);
    if (!text) { networkStop(); return fail("Not enough memory to read update information."); }
    bool ok = transfer(UPDATE_CHECK_URL, NULL, 65536, NULL, text, NULL);
    networkStop();
    if (ok) ok = UPDATE_PARSE_RELEASE(text, release);
    free(text);
    if (!ok && (responseStatus == 403 || responseStatus == 429)) return fail("GitHub is limiting update checks. Try again later.");
    if (!ok) return fail(transportError[0] ? transportError : "Could not read update information. Check Wi-Fi and the console date, then try again.");
    return NULL;
}
static bool ciaInstall(const char *path) {
    Handle file = 0, install = 0;
    unsigned char *buffer = NULL;
    bool ok = false;
    if (R_FAILED(amInit())) return false;
    FS_Path archivePath = fsMakePath(PATH_EMPTY, "");
    // Inspect the CIA title before granting the install service any bytes.
    if (R_FAILED(FSUSER_OpenFileDirectly(&file, ARCHIVE_SDMC, archivePath,
        fsMakePath(PATH_ASCII, path + 5), FS_OPEN_READ, 0))) goto end;
    AM_TitleInfo info;
    if (R_FAILED(AM_GetCiaFileInfo(MEDIATYPE_SD, &info, file)) || info.titleID != UPDATE_TITLE_ID) goto end;
    buffer = malloc(UPDATE_INSTALL_BUFFER);
    if (!buffer) goto end;
    if (R_FAILED(AM_StartCiaInstall(MEDIATYPE_SD, &install))) goto end;
    u64 size; if (R_FAILED(FSFILE_GetSize(file, &size))) goto abort;
    for (u64 offset = 0; offset < size;) {
        u32 count = 0, written = 0, wanted = size - offset > UPDATE_INSTALL_BUFFER ? UPDATE_INSTALL_BUFFER : (u32)(size - offset);
        if (!progress("Installing Pet3DS. Keep power on.", (u32)offset, (u32)size) ||
            R_FAILED(FSFILE_Read(file, &count, offset, buffer, wanted)) || count != wanted ||
            R_FAILED(FSFILE_Write(install, &written, offset, buffer, count, 0)) || written != count) goto abort;
        offset += count;
    }
    if (R_FAILED(AM_FinishCiaInstall(install))) goto abort;
    install = 0; ok = true; goto end;
abort:
    AM_CancelCIAInstall(install); install = 0;
end:
    if (file) FSFILE_Close(file);
    free(buffer);
    amExit(); return ok;
}
const char *updateInstall(const UpdateRelease *release, const char *launcherPath, UpdateProgress fn, void *context) {
    const char *result = networkStart(fn, context);
    if (result) return result;
    if (!storageDirectory("sdmc:/3ds") || !storageDirectory("sdmc:/3ds/Pet3DS") ||
        !storageDirectory("sdmc:/3ds/Pet3DS/update")) { networkStop(); return fail("Could not prepare the update folder on the SD card."); }
    char url[256], target[512], staged[544], backup[544];
    bool homebrew = envIsHomebrew();
    if (homebrew && !release->metadata.size) {
        networkStop(); return fail("This release has no launcher metadata. The installed app was kept.");
    }
    if (homebrew && !updateLauncherPath(launcherPath, target, sizeof(target))) {
        networkStop(); return fail("Could not identify this 3DSX path. Launch Pet3DS from /3ds/ and try again.");
    }
    if (!homebrew) strcpy(target, STAGE "Pet3DS.cia");
    snprintf(staged, sizeof(staged), "%s.new", target);
    startupTrace("Update: downloading and verifying executable");
    bool ok = fetchExecutable(release, homebrew, staged);
    if (ok && homebrew) ok = fileMagic(staged, "3DSX");
    if (!ok) { networkStop(); return fail("Download, decompression or checksum verification failed. The installed app was kept."); }
    if (homebrew) {
        char metadata[512], metadataStage[544], metadataBackup[544];
        strcpy(metadata, target); strcpy(metadata + strlen(metadata) - 5, ".smdh");
        snprintf(metadataStage, sizeof(metadataStage), "%s.new", metadata);
        snprintf(metadataBackup, sizeof(metadataBackup), "%s.previous", metadata);
        if (!updateDownloadUrl(url, sizeof(url), release, "Pet3DS-UI.smdh")) {
            remove(staged); networkStop(); return fail("Invalid launcher metadata path.");
        }
        ok = download(url, metadataStage, &release->metadata);
        if (ok) ok = fileMagic(metadataStage, "SMDH");
        networkStop();
        if (!ok) { remove(staged); remove(metadataStage); return fail("Launcher metadata download failed. The installed app was kept."); }
        snprintf(backup, sizeof(backup), "%.*s.previous.3dsx", (int)strlen(target) - 5, target);
        if (!progress("Activating verified update", 0, 0)) { remove(staged); remove(metadataStage); return fail("Update cancelled."); }
        // The running 3DSX holds its embedded RomFS open. Release it before
        // replacing the file, as 3dsDL does; cached UI textures remain usable.
        romfsExit();
        romfsDetached = true;
        // Only the executable determines the running version. Preserve its previous
        // file as a launchable recovery entry, including across a power interruption.
        bool metadataReplaced = updateReplace(metadataStage, metadata, metadataBackup);
        ok = metadataReplaced && updateReplace(staged, target, backup);
        if (!ok) {
            remove(staged); remove(metadataStage);
            // Best-effort rollback of metadata if executable activation failed.
            struct stat previous;
            if (metadataReplaced && stat(metadataBackup, &previous) == 0) { remove(metadata); rename(metadataBackup, metadata); }
            if (R_SUCCEEDED(romfsInit())) romfsDetached = false;
        }
    } else {
        networkStop();
        startupTrace("Update: verified CIA; starting AM installation");
        ok = ciaInstall(staged);
        startupTrace(ok ? "Update: CIA installation completed" : "Update: CIA installation failed");
        remove(staged);
    }
    if (!ok) return fail("Could not activate the update. A previous 3DSX is kept as a recovery entry; CIA errors require retrying the update.");
    return NULL;
}
