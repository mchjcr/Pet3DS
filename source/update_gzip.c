#include "update.h"
#include <mbedtls/sha256.h>
#include <zlib.h>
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

bool updateUnpackGzip(const char *source, const char *destination,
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
    FILE *output = fopen(destination, "wb");
    if (!output) { fclose(input); return false; }
    const unsigned inputSize = 32 * 1024;
    unsigned char *buffers = malloc(inputSize + UPDATE_FILE_BUFFER);
    z_stream stream = {0};
    bool initialized = buffers && inflateInit2(&stream, 15 + 16) == Z_OK;
    bool ok = initialized;
    mbedtls_sha256_context packedHash, rawHash;
    mbedtls_sha256_init(&packedHash); mbedtls_sha256_init(&rawHash);
    if (mbedtls_sha256_starts(&packedHash, 0) || mbedtls_sha256_starts(&rawHash, 0)) ok = false;
    uint32_t loaded = 0, written = 0;
    int status = Z_OK;
    if (ok && progress) ok = progress(context, "Decompressing verified update", 0, original->size);
    while (ok && status != Z_STREAM_END) {
        if (!stream.avail_in) {
            size_t count = fread(buffers, 1, inputSize, input);
            if (!count || count > compressed->size - loaded ||
                mbedtls_sha256_update(&packedHash, buffers, count)) { ok = false; break; }
            loaded += count;
            stream.next_in = buffers; stream.avail_in = count;
        }
        stream.next_out = buffers + inputSize;
        stream.avail_out = UPDATE_FILE_BUFFER;
        unsigned before = stream.avail_in;
        status = inflate(&stream, Z_NO_FLUSH);
        unsigned count = UPDATE_FILE_BUFFER - stream.avail_out;
        if ((status != Z_OK && status != Z_STREAM_END) || count > original->size - written ||
            (!count && stream.avail_in == before)) { ok = false; break; }
        if (count && (fwrite(buffers + inputSize, 1, count, output) != count ||
                      mbedtls_sha256_update(&rawHash, buffers + inputSize, count))) { ok = false; break; }
        written += count;
        if (progress) ok = progress(context, "Decompressing verified update", written, original->size);
    }
    // Accept exactly one complete gzip member, with no trailing bytes.
    ok = ok && status == Z_STREAM_END && !stream.avail_in && loaded == compressed->size &&
         written == original->size && fgetc(input) == EOF && !ferror(input) &&
         hashMatches(&packedHash, compressed->sha256) && hashMatches(&rawHash, original->sha256);
    if (initialized) inflateEnd(&stream);
    mbedtls_sha256_free(&packedHash); mbedtls_sha256_free(&rawHash);
    free(buffers);
    if (fflush(output) != 0 || ferror(output)) ok = false;
    if (fclose(output) != 0) ok = false;
    if (fclose(input) != 0) ok = false;
    if (!ok) remove(destination);
    return ok;
}
