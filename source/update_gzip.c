#include "update.h"
#include <mbedtls/sha256.h>
#include <zlib.h>
#include <lz4frame.h>
#include <unistd.h>
#if defined(__3DS__) && defined(PET3DS_STARTUP_TEST)
#include <3ds.h>
#include "startup.h"
#define NOW osGetTime()
#else
#define NOW 0u
#endif
#include <sys/stat.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static bool hashMatches(mbedtls_sha256_context *hash, const char *expected) {
    unsigned char digest[32];
    char hex[65];
    if (mbedtls_sha256_finish(hash, digest) != 0) return false;
    for (unsigned i = 0; i < 32; i++) snprintf(hex + i * 2, 3, "%02x", digest[i]);
    return strcmp(hex, expected) == 0;
}

static bool unpack(bool lz4, const char *source, const char *destination,
                      const UpdateAsset *compressed, const UpdateAsset *original,
                      UpdateProgress progress, void *context) {
    if (!source || !destination || !strcmp(source, destination) ||
        !compressed || !original || !compressed->size || !original->size ||
        compressed->size > UPDATE_MAX_BYTES || original->size > UPDATE_MAX_BYTES ||
        strlen(compressed->sha256) != 64 || strlen(original->sha256) != 64) return false;
    struct stat info;
    if (stat(source, &info) != 0 || !S_ISREG(info.st_mode) || info.st_size != compressed->size) return false;
    FILE *input = fopen(source, "rb");
    if (!input) return false;
    uint64_t started = NOW, readMs = 0, decodeMs = 0, hashMs = 0, writeMs = 0;
    unsigned writes = 0;
    FILE *output = fopen(destination, "wb");
    if (!output) { fclose(input); return false; }
    // Match 3dsDL's 256 KiB input and grouped output; avoid double-buffering input.
    const unsigned inputSize = UPDATE_FILE_BUFFER;
    setvbuf(input, NULL, _IONBF, 0);
    unsigned char *buffers = malloc(inputSize + 2 * UPDATE_FILE_BUFFER);
    z_stream stream = {0};
    LZ4F_dctx *frame = NULL;
    bool initialized = buffers && (lz4 ? !LZ4F_isError(LZ4F_createDecompressionContext(&frame, LZ4F_VERSION)) :
                                  inflateInit2(&stream, 15 + 16) == Z_OK);
    // Full buffering groups short decoder writes into 256 KiB SD operations.
    // Preallocation avoids repeated FAT chain growth and detects lack of space early.
    bool storage = buffers && !setvbuf(output, (char *)buffers + inputSize + UPDATE_FILE_BUFFER,
                                       _IOFBF, UPDATE_FILE_BUFFER) &&
                   !ftruncate(fileno(output), original->size);
    bool ok = initialized && storage;
    uint64_t prepared = NOW;
    mbedtls_sha256_context packedHash, rawHash;
    mbedtls_sha256_init(&packedHash); mbedtls_sha256_init(&rawHash);
    if (mbedtls_sha256_starts(&packedHash, 0) || mbedtls_sha256_starts(&rawHash, 0)) ok = false;
    uint32_t loaded = 0, written = 0;
    int status = Z_OK;
    bool headerRead = false;
    if (ok && progress) ok = progress(context, "Decompressing verified update", 0, original->size);
    while (ok && status != Z_STREAM_END) {
        if (!stream.avail_in) {
            uint64_t tick = NOW;
            size_t count = fread(buffers, 1, inputSize, input);
            readMs += NOW - tick;
            tick = NOW;
            if (!count || count > compressed->size - loaded ||
                mbedtls_sha256_update(&packedHash, buffers, count)) { ok = false; break; }
            hashMs += NOW - tick;
            loaded += count;
            stream.next_in = buffers; stream.avail_in = count;
        }
        stream.next_out = buffers + inputSize;
        stream.avail_out = UPDATE_FILE_BUFFER;
        unsigned before = stream.avail_in;
        uint64_t tick = NOW;
        if (lz4) {
            if (!headerRead) {
                LZ4F_frameInfo_t info = {0};
                size_t used = stream.avail_in;
                size_t result = LZ4F_getFrameInfo(frame, &info, stream.next_in, &used);
                if (LZ4F_isError(result) || info.frameType != LZ4F_frame ||
                    info.blockSizeID != LZ4F_max64KB || info.dictID ||
                    (info.contentSize && info.contentSize != original->size)) { ok = false; break; }
                stream.next_in += used; stream.avail_in -= used;
                headerRead = true;
            }
            size_t in = stream.avail_in, out = stream.avail_out;
            size_t result = LZ4F_decompress(frame, stream.next_out, &out, stream.next_in, &in, NULL);
            if (LZ4F_isError(result)) { ok = false; break; }
            stream.next_in += in; stream.avail_in -= in;
            stream.avail_out -= out;
            status = result == 0 ? Z_STREAM_END : Z_OK;
        } else status = inflate(&stream, Z_NO_FLUSH);
        decodeMs += NOW - tick;
        unsigned count = UPDATE_FILE_BUFFER - stream.avail_out;
        if ((status != Z_OK && status != Z_STREAM_END) || count > original->size - written ||
            (!count && stream.avail_in == before)) { ok = false; break; }
        if (count) {
            tick = NOW; writes++;
            bool stored = fwrite(buffers + inputSize, 1, count, output) == count;
            writeMs += NOW - tick;
            tick = NOW;
            bool hashed = !mbedtls_sha256_update(&rawHash, buffers + inputSize, count);
            hashMs += NOW - tick;
            if (!stored || !hashed) { ok = false; break; }
        }
        written += count;
        if (progress) ok = progress(context, "Decompressing verified update", written, original->size);
    }
    // Accept exactly one complete gzip member or LZ4 frame, with no trailing bytes.
    ok = ok && status == Z_STREAM_END && !stream.avail_in && loaded == compressed->size &&
         written == original->size && fgetc(input) == EOF && !ferror(input) &&
         hashMatches(&packedHash, compressed->sha256) && hashMatches(&rawHash, original->sha256);
    if (frame) LZ4F_freeDecompressionContext(frame);
    if (initialized && !lz4) inflateEnd(&stream);
    mbedtls_sha256_free(&packedHash); mbedtls_sha256_free(&rawHash);
    uint64_t closing = NOW;
    if (fflush(output) != 0 || ferror(output)) ok = false;
    if (fclose(output) != 0) ok = false;
    if (fclose(input) != 0) ok = false;
    writeMs += NOW - closing;
#if defined(__3DS__) && defined(PET3DS_STARTUP_TEST)
    char timing[240];
    snprintf(timing, sizeof(timing), "Unpack %s %s: %lu/%lu bytes; prepare %llu read %llu decode %llu hash %llu write/close %llu total %llu ms; %u buffered writes",
        lz4 ? "LZ4" : "gzip", ok ? "OK" : "stopped", (unsigned long)written, (unsigned long)original->size,
        (unsigned long long)(prepared-started), (unsigned long long)readMs, (unsigned long long)decodeMs,
        (unsigned long long)hashMs, (unsigned long long)writeMs, (unsigned long long)(NOW-started), writes);
    startupTrace(timing);
#else
    (void)started; (void)prepared; (void)readMs; (void)decodeMs; (void)hashMs; (void)writeMs; (void)writes;
#endif
    free(buffers);
    if (!ok) remove(destination);
    return ok;
}

// Both transports share bounded storage, integrity checks and cancellation.
bool updateUnpackGzip(const char *source, const char *destination,
                      const UpdateAsset *compressed, const UpdateAsset *original,
                      UpdateProgress progress, void *context) {
    return unpack(false, source, destination, compressed, original, progress, context);
}
bool updateUnpackLz4(const char *source, const char *destination,
                     const UpdateAsset *compressed, const UpdateAsset *original,
                     UpdateProgress progress, void *context) {
    return unpack(true, source, destination, compressed, original, progress, context);
}
