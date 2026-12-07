#include "luma.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <ctype.h>
#include <errno.h>
#ifdef __3DS__
#include <3ds/result.h>
#endif

#define LUMA_CONFIG "sdmc:/luma/config.ini"
#define LUMA_BACKUP "sdmc:/luma/config.ini.pet3ds-backup"
#define LUMA_STAGE "sdmc:/luma/config.ini.pet3ds-new"
#define LUMA_MAX_CONFIG 32768

static bool missingFile(void) {
    if (errno == ENOENT) return true;
#ifdef __3DS__
    // libctru may retain the native FS Result in errno rather than ENOENT.
    return errno < 0 && R_MODULE(errno) == RM_FS && R_SUMMARY(errno) == RS_NOTFOUND;
#else
    return false;
#endif
}

static bool equal(const char *start, const char *end, const char *value) {
    return end - start == (int)strlen(value) && !memcmp(start, value, end - start);
}
static bool number(const char *start, const char *end, unsigned *value) {
    if (start == end) return false;
    unsigned n = 0;
    while (start < end) {
        if (!isdigit((unsigned char)*start) || n > 1000) return false;
        n = n * 10 + (*start++ - '0');
    }
    *value = n; return true;
}
bool lumaIniParse(const char *text, size_t size, LumaIni *info) {
    if (!size || size > LUMA_MAX_CONFIG || memchr(text, 0, size)) return false;
    unsigned section = 0, flags = 0;
    LumaIni parsed = {0};
    for (size_t offset = 0; offset < size;) {
        const char *line = text + offset, *end = memchr(line, '\n', size - offset);
        if (!end) end = text + size;
        offset = end - text + (end < text + size);
        while (line < end && isspace((unsigned char)*line)) line++;
        while (end > line && isspace((unsigned char)end[-1])) end--;
        if (line == end || *line == ';' || *line == '#') continue;
        if (*line == '[') {
            const char *close = memchr(line, ']', end - line);
            if (!close) return false;
            section = equal(line + 1, close, "boot") ? 1 : equal(line + 1, close, "meta") ? 2 : 0;
            continue;
        }
        const char *equals = memchr(line, '=', end - line);
        if (!equals) return false;
        const char *keyEnd = equals;
        while (keyEnd > line && isspace((unsigned char)keyEnd[-1])) keyEnd--;
        const char *value = equals + 1;
        while (value < end && isspace((unsigned char)*value)) value++;
        const char *valueEnd = value;
        while (valueEnd < end && !isspace((unsigned char)*valueEnd) && *valueEnd != ';' && *valueEnd != '#') valueEnd++;
        unsigned bit = 0;
        if (section == 1 && equal(line, keyEnd, "enable_game_patching")) {
            bit = 1;
            if (valueEnd - value != 1 || (*value != '0' && *value != '1')) return false;
            parsed.enabled = *value == '1'; parsed.valueOffset = value - text;
        } else if (section == 2 && equal(line, keyEnd, "config_version_major")) {
            bit = 2; if (!number(value, valueEnd, &parsed.formatMajor)) return false;
        } else if (section == 2 && equal(line, keyEnd, "config_version_minor")) {
            bit = 4; if (!number(value, valueEnd, &parsed.formatMinor)) return false;
        }
        if (bit && (flags & bit)) return false;
        if (bit) {
            const char *rest = valueEnd;
            while (rest < end && isspace((unsigned char)*rest)) rest++;
            if (rest < end && *rest != ';' && *rest != '#') return false;
        }
        flags |= bit;
    }
    if (flags != 7 || parsed.formatMajor != 3 || parsed.formatMinor > 16) return false;
    *info = parsed; return true;
}
static char *readConfig(size_t *size, LumaIni *info) {
    FILE *file = fopen(LUMA_CONFIG, "rb");
    if (!file) return NULL;
    char *text = malloc(LUMA_MAX_CONFIG + 1);
    if (!text) { fclose(file); return NULL; }
    *size = fread(text, 1, LUMA_MAX_CONFIG + 1, file);
    bool ok = !ferror(file) && lumaIniParse(text, *size, info);
    fclose(file);
    if (!ok) { free(text); return NULL; }
    return text;
}
LumaPatching lumaStoredPatching(void) {
    size_t size; LumaIni info;
    char *text = readConfig(&size, &info);
    if (!text) return LUMA_UNKNOWN;
    free(text); return info.enabled ? LUMA_ENABLED : LUMA_DISABLED;
}
static bool writeFile(const char *path, const char *data, size_t size) {
    FILE *file = fopen(path, "wb");
    if (!file) return false;
    bool ok = fwrite(data, 1, size, file) == size && fflush(file) == 0;
    if (fclose(file)) ok = false;
    return ok;
}
const char *lumaEnablePatching(void) {
    size_t size; LumaIni info;
    char *text = readConfig(&size, &info);
    if (!text) return "Could not read a supported Luma config.ini. Enable game patching manually in Luma's boot menu.";
    if (info.enabled) { free(text); return NULL; }
    const char *old = "sdmc:/luma/config.ini.pet3ds-old";
    FILE *pending = fopen(old, "rb");
    if (pending || !missingFile()) {
        if (pending) fclose(pending);
        free(text); return "A previous Luma save needs recovery. Original config is kept.";
    }
    // Keep a separate original backup, and only edit the one option byte.
    FILE *backup = fopen(LUMA_BACKUP, "rb");
    if (backup) fclose(backup);
    else if (!missingFile() || !writeFile(LUMA_BACKUP, text, size)) {
        free(text); return "Could not back up Luma config. No setting was changed.";
    }
    text[info.valueOffset] = '1';
    bool ok = writeFile(LUMA_STAGE, text, size);
    text[info.valueOffset] = '0';
    if (!ok) { free(text); remove(LUMA_STAGE); return "Could not prepare Luma config. The original is kept."; }
    // Detect edits made by another app while the new file was being prepared.
    size_t currentSize; LumaIni currentInfo;
    char *current = readConfig(&currentSize, &currentInfo);
    bool unchanged = current && currentSize == size && !memcmp(current, text, size);
    free(current);
    free(text);
    if (!unchanged) { remove(LUMA_STAGE); return "Luma config changed during saving. Try again; no setting was replaced."; }
    if (rename(LUMA_CONFIG, old)) { remove(LUMA_STAGE); return "Could not prepare Luma activation. Original config is kept."; }
    if (rename(LUMA_STAGE, LUMA_CONFIG)) {
        rename(old, LUMA_CONFIG); remove(LUMA_STAGE);
        return "Could not activate Luma config. Check config.ini.pet3ds-backup before rebooting.";
    }
    remove(old);
    return NULL;
}
