#include "update.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <ctype.h>
#include <errno.h>
#include <sys/stat.h>
#define JSMN_STATIC
#define JSMN_STRICT
#include "vendor/jsmn.h"

static bool version(const char *text, unsigned numbers[3]) {
    const char *p = text;
    for (unsigned i = 0; i < 3; i++) {
        if (!isdigit((unsigned char)*p)) return false;
        char *end;
        unsigned long n = strtoul(p, &end, 10);
        if (n > (i == 2 ? 15u : 63u) || end - p > 3) return false;
        numbers[i] = (unsigned)n;
        p = end;
        if (i < 2 && *p++ != '.') return false;
    }
    return !*p || !strcmp(p, "-dev");
}

int updateVersionCompare(const char *left, const char *right) {
    unsigned a[3], b[3];
    if (!version(left, a) || !version(right, b)) return 0;
    for (unsigned i = 0; i < 3; i++)
        if (a[i] != b[i]) return a[i] > b[i] ? 1 : -1;
    bool ad = strstr(left, "-dev") != NULL, bd = strstr(right, "-dev") != NULL;
    return ad == bd ? 0 : ad ? -1 : 1;
}

bool updateParse(const char *text, UpdateRelease *release) {
    UpdateRelease parsed = {0};
    char extra;
    char sizes[5][16];
    int consumed = 0;
    bool lz4 = !strncmp(text, "PET3DS-UPDATE 3\n", 16);
    bool gzip = lz4 || !strncmp(text, "PET3DS-UPDATE 2\n", 16);
    int fields;
    if (lz4) {
        fields = sscanf(text, "PET3DS-UPDATE 3\nversion %31s\ncia %15s %64s\n3dsx %15s %64s\nsmdh %15s %64s\ncia-lz4 %15s %64s\n3dsx-lz4 %15s %64s\n%n",
            parsed.version, sizes[0], parsed.cia.sha256, sizes[1], parsed.launcher.sha256,
            sizes[2], parsed.metadata.sha256, sizes[3], parsed.ciaLz4.sha256,
            sizes[4], parsed.launcherLz4.sha256, &consumed);
    } else if (gzip) {
        fields = sscanf(text, "PET3DS-UPDATE 2\nversion %31s\ncia %15s %64s\n3dsx %15s %64s\nsmdh %15s %64s\ncia-gzip %15s %64s\n3dsx-gzip %15s %64s\n%n",
            parsed.version, sizes[0], parsed.cia.sha256, sizes[1], parsed.launcher.sha256,
            sizes[2], parsed.metadata.sha256, sizes[3], parsed.ciaGzip.sha256,
            sizes[4], parsed.launcherGzip.sha256, &consumed);
    } else {
        fields = sscanf(text, "PET3DS-UPDATE 1\nversion %31s\ncia %15s %64s\n3dsx %15s %64s\nsmdh %15s %64s\n%n",
            parsed.version, sizes[0], parsed.cia.sha256, sizes[1],
            parsed.launcher.sha256, sizes[2], parsed.metadata.sha256, &consumed);
    }
    unsigned numbers[3];
    if (fields != (gzip ? 11 : 7) || !consumed || sscanf(text + consumed, " %c", &extra) == 1 ||
        !version(parsed.version, numbers) || strstr(parsed.version, "-dev")) return false;
    UpdateAsset *assets[] = {&parsed.cia, &parsed.launcher, &parsed.metadata, lz4 ? &parsed.ciaLz4 : &parsed.ciaGzip, lz4 ? &parsed.launcherLz4 : &parsed.launcherGzip};
    for (unsigned i = 0; i < (gzip ? 5u : 3u); i++) {
        for (const char *p = sizes[i]; *p; p++) if (!isdigit((unsigned char)*p)) return false;
        errno = 0;
        unsigned long size = strtoul(sizes[i], NULL, 10);
        if (errno || !size || size > UPDATE_MAX_BYTES) return false;
        assets[i]->size = (uint32_t)size;
        if (!assets[i]->size || assets[i]->size > UPDATE_MAX_BYTES || strlen(assets[i]->sha256) != 64) return false;
        for (unsigned j = 0; j < 64; j++)
            if (!isxdigit((unsigned char)assets[i]->sha256[j]) || isupper((unsigned char)assets[i]->sha256[j])) return false;
    }
    if (parsed.metadata.size != 0x36C0 || (gzip &&
        (assets[3]->size >= parsed.cia.size || assets[4]->size >= parsed.launcher.size))) return false;
    *release = parsed;
    return true;
}

static bool jsonEqual(const char *text, const jsmntok_t *tokens, int index, const char *value) {
    return index >= 0 && tokens[index].end - tokens[index].start == (int)strlen(value) &&
        !memcmp(text + tokens[index].start, value, strlen(value));
}
static int jsonSkip(const jsmntok_t *tokens, int count, int index) {
    int end = tokens[index].end;
    while (++index < count && tokens[index].start < end) {}
    return index;
}
static int jsonField(const char *text, const jsmntok_t *tokens, int count, int object, const char *key) {
    if (object < 0 || tokens[object].type != JSMN_OBJECT) return -1;
    int found = -1;
    for (int at = object + 1; at < count && tokens[at].start < tokens[object].end;) {
        if (tokens[at].type != JSMN_STRING || at + 1 >= count) return -1;
        if (jsonEqual(text, tokens, at, key)) {
            if (found >= 0) return -1;
            found = at + 1;
        }
        at = jsonSkip(tokens, count, at + 1);
    }
    return found;
}
static bool jsonAsset(const char *text, const jsmntok_t *tokens, int count, int object, UpdateAsset *asset) {
    int size = jsonField(text, tokens, count, object, "size");
    int digest = jsonField(text, tokens, count, object, "digest");
    if (size < 0 || digest < 0 || tokens[size].type != JSMN_PRIMITIVE || tokens[digest].type != JSMN_STRING) return false;
    unsigned long bytes = 0;
    for (int i = tokens[size].start; i < tokens[size].end; i++) {
        if (!isdigit((unsigned char)text[i])) return false;
        bytes = bytes * 10 + (text[i] - '0');
        if (bytes > UPDATE_MAX_BYTES) return false;
    }
    if (!bytes || tokens[digest].end - tokens[digest].start != 71 ||
        memcmp(text + tokens[digest].start, "sha256:", 7)) return false;
    for (unsigned i = 0; i < 64; i++) {
        char c = text[tokens[digest].start + 7 + i];
        if (!isdigit((unsigned char)c) && !(c >= 'a' && c <= 'f')) return false;
        asset->sha256[i] = c;
    }
    asset->sha256[64] = 0;
    asset->size = (uint32_t)bytes;
    return true;
}

bool updateParseGitHub(const char *text, UpdateRelease *release) {
    size_t length = strlen(text);
    if (!length || length > 65536) return false;
    jsmntok_t *tokens = malloc(2048 * sizeof(*tokens));
    if (!tokens) return false;
    jsmn_parser parser;
    jsmn_init(&parser);
    int count = jsmn_parse(&parser, text, length, tokens, 2048);
    bool ok = false;
    UpdateRelease parsed = {0};
    if (count < 1 || tokens[0].type != JSMN_OBJECT) goto end;
    for (size_t i = tokens[0].end; i < length; i++) if (!isspace((unsigned char)text[i])) goto end;
    int tag = jsonField(text, tokens, count, 0, "tag_name");
    int draft = jsonField(text, tokens, count, 0, "draft");
    int prerelease = jsonField(text, tokens, count, 0, "prerelease");
    int assets = jsonField(text, tokens, count, 0, "assets");
    if (tag < 0 || assets < 0 || tokens[tag].type != JSMN_STRING || tokens[assets].type != JSMN_ARRAY ||
        draft < 0 || prerelease < 0 || tokens[draft].type != JSMN_PRIMITIVE || tokens[prerelease].type != JSMN_PRIMITIVE ||
        !jsonEqual(text, tokens, draft, "false") || !jsonEqual(text, tokens, prerelease, "false")) goto end;
    int tagLength = tokens[tag].end - tokens[tag].start;
    if (tagLength < 2 || tagLength > 32 || text[tokens[tag].start] != 'v') goto end;
    memcpy(parsed.version, text + tokens[tag].start + 1, tagLength - 1);
    unsigned numbers[3];
    if (!version(parsed.version, numbers) || strchr(parsed.version, '-')) goto end;
    bool cia = false, launcher = false, metadata = false, ciaGzip = false, launcherGzip = false, ciaLz4 = false, launcherLz4 = false;
    for (int at = assets + 1; at < count && tokens[at].start < tokens[assets].end; at = jsonSkip(tokens, count, at)) {
        if (tokens[at].type != JSMN_OBJECT) goto end;
        int name = jsonField(text, tokens, count, at, "name");
        if (name < 0 || tokens[name].type != JSMN_STRING) goto end;
        if (jsonEqual(text, tokens, name, "Pet3DS.cia")) {
            if (cia || !jsonAsset(text, tokens, count, at, &parsed.cia)) goto end;
            cia = true;
        } else if (jsonEqual(text, tokens, name, "Pet3DS-UI.3dsx")) {
            if (launcher || !jsonAsset(text, tokens, count, at, &parsed.launcher)) goto end;
            launcher = true;
        } else if (jsonEqual(text, tokens, name, "Pet3DS.cia.lz4")) {
            if (ciaLz4 || !jsonAsset(text, tokens, count, at, &parsed.ciaLz4)) goto end;
            ciaLz4 = true;
        } else if (jsonEqual(text, tokens, name, "Pet3DS-UI.3dsx.lz4")) {
            if (launcherLz4 || !jsonAsset(text, tokens, count, at, &parsed.launcherLz4)) goto end;
            launcherLz4 = true;
        } else if (jsonEqual(text, tokens, name, "Pet3DS.cia.gz")) {
            if (ciaGzip || !jsonAsset(text, tokens, count, at, &parsed.ciaGzip)) goto end;
            ciaGzip = true;
        } else if (jsonEqual(text, tokens, name, "Pet3DS-UI.3dsx.gz")) {
            if (launcherGzip || !jsonAsset(text, tokens, count, at, &parsed.launcherGzip)) goto end;
            launcherGzip = true;
        } else if (jsonEqual(text, tokens, name, "Pet3DS-UI.smdh")) {
            if (metadata || !jsonAsset(text, tokens, count, at, &parsed.metadata) || parsed.metadata.size != 0x36C0) goto end;
            metadata = true;
        }
    }
    // Older releases have no standalone SMDH. They can still be checked;
    // a 3DSX update requires metadata before downloading/replacing anything.
    if (!cia || !launcher || (ciaGzip && parsed.ciaGzip.size >= parsed.cia.size) ||
        (launcherGzip && parsed.launcherGzip.size >= parsed.launcher.size) ||
        (ciaLz4 && parsed.ciaLz4.size >= parsed.cia.size) ||
        (launcherLz4 && parsed.launcherLz4.size >= parsed.launcher.size)) goto end;
    *release = parsed;
    ok = true;
end:
    free(tokens);
    return ok;
}

bool updateLauncherPath(const char *argument, char *path, size_t capacity) {
    if (!argument) return false;
    const char *tail = argument;
    if (!strncmp(tail, "sdmc:", 5)) tail += 5;
    size_t length = strlen(tail);
    if (*tail != '/' || length < 6 || strcmp(tail + length - 5, ".3dsx") ||
        strstr(tail, "//") || strstr(tail, "/../") || strstr(tail, "/./") || strchr(tail, ':') ||
        strncmp(tail, "/3ds/", 5) || length + 6 > capacity) return false;
    for (const char *p = tail; *p; p++) if ((unsigned char)*p < 32) return false;
    memcpy(path, "sdmc:", 5);
    memcpy(path + 5, tail, length + 1);
    return true;
}

bool updateReplace(const char *staged, const char *target, const char *backup) {
    struct stat info;
    if (stat(staged, &info) != 0 || !S_ISREG(info.st_mode)) return false;
    bool existing = stat(target, &info) == 0;
    if (existing && !S_ISREG(info.st_mode)) return false;
    if (!existing && errno != ENOENT) return false;
    if (existing) {
        if (remove(backup) != 0 && errno != ENOENT) return false;
        if (rename(target, backup) != 0) return false;
    }
    if (rename(staged, target) == 0) return true;
    if (existing) rename(backup, target);
    return false;
}
