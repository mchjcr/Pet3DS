// Host-only deterministic LZ4 HC packaging and independent frame roundtrip.
#include <lz4frame.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
int main(int argc, char **argv) {
    if (argc != 3) return 1;
    FILE *in = fopen(argv[1], "rb");
    if (!in || fseek(in, 0, SEEK_END)) return 2;
    long size = ftell(in);
    if (size <= 0 || size > 64 * 1024 * 1024 || fseek(in, 0, SEEK_SET)) return 3;
    unsigned char *raw = malloc(size), *decoded = malloc(size);
    if (!raw || !decoded || fread(raw, 1, size, in) != (size_t)size || fclose(in)) return 4;
    LZ4F_preferences_t prefs = {0};
    prefs.compressionLevel = 9;
    prefs.frameInfo.blockSizeID = LZ4F_max64KB;
    prefs.frameInfo.blockMode = LZ4F_blockLinked;
    prefs.frameInfo.contentSize = size;
    prefs.frameInfo.contentChecksumFlag = LZ4F_contentChecksumEnabled;
    prefs.frameInfo.blockChecksumFlag = LZ4F_blockChecksumEnabled;
    size_t bound = LZ4F_compressFrameBound(size, &prefs);
    unsigned char *packed = malloc(bound);
    if (!packed) return 5;
    size_t count = LZ4F_compressFrame(packed, bound, raw, size, &prefs);
    if (LZ4F_isError(count) || count >= (size_t)size) return 6;
    LZ4F_dctx *ctx = NULL;
    if (LZ4F_isError(LZ4F_createDecompressionContext(&ctx, LZ4F_VERSION))) return 7;
    size_t from = count, to = size;
    size_t result = LZ4F_decompress(ctx, decoded, &to, packed, &from, NULL);
    LZ4F_freeDecompressionContext(ctx);
    if (LZ4F_isError(result) || result || from != count || to != (size_t)size || memcmp(raw, decoded, size)) return 8;
    FILE *out = fopen(argv[2], "wb");
    if (!out || fwrite(packed, 1, count, out) != count || fclose(out)) return 9;
    free(raw); free(decoded); free(packed);
    return 0;
}
