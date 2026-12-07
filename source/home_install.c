#if !defined(__3DS__) && !defined(_POSIX_C_SOURCE)
#define _POSIX_C_SOURCE 200809L
#endif
#include "home_install.h"
#include "home_profile.h"
#include "catalogue.h"
#include "storage.h"

#include <dirent.h>
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>
#ifdef __3DS__
#include <3ds/result.h>
#endif

#define STAGE "sdmc:/luma/titles/Pet3DS-stage"
#define JOURNAL "sdmc:/3ds/Pet3DS/home-operation.bin"
#define RESTART_PENDING "sdmc:/3ds/Pet3DS/home-restart-pending.bin"
#define MARKER "PET3DS.id"
#define BACKUPS "sdmc:/luma/backups/Pet3DS"
#define MAX_ARCHIVE 0xFFFFFFu

static bool backupCleanupIncomplete;

bool homeBackupCleanupPending(void) { return backupCleanupIncomplete; }

typedef struct {
    uint8_t *data;
    size_t size;
    bool owned;
} FileData;

typedef struct {
    uint32_t magic;
    uint32_t restore;
    uint64_t id;
    char backup[160];
} Operation;

static HomeRegion operationRegion(const Operation *operation) {
    char expected[160];
    for (HomeRegion region = HOME_USA; region < HOME_UNKNOWN; region++) {
        snprintf(expected, sizeof(expected), "sdmc:/luma/backups/Pet3DS/%llu/%s",
                 (unsigned long long)operation->id, homeRegionInfo(region)->title);
        if (!strcmp(expected, operation->backup)) return region;
    }
    return HOME_UNKNOWN;
}

static void activePath(char *path, size_t size, HomeRegion region) {
    snprintf(path, size, "sdmc:/luma/titles/%s", homeRegionInfo(region)->title);
}

static uint32_t read32(const void *source) {
    uint32_t value;
    memcpy(&value, source, sizeof(value));
    return value;
}

static void write32(void *destination, uint32_t value) {
    memcpy(destination, &value, sizeof(value));
}

static void writeFloat(void *destination, float value) {
    memcpy(destination, &value, sizeof(value));
}

static int exists(const char *path) {
    struct stat info;
    if (stat(path, &info) == 0) return 1;
#ifdef __3DS__
    if (errno < 0 && R_MODULE(errno) == RM_FS && R_SUMMARY(errno) == RS_NOTFOUND) return 0;
#endif
    return errno == ENOENT ? 0 : -1;
}

static bool directory(const char *path) {
    return storageDirectory(path);
}

static int fileInfo(const char *path, struct stat *info) {
#ifdef __3DS__
    // The SD filesystem has no symbolic links.
    return stat(path, info);
#else
    return lstat(path, info);
#endif
}

static bool readFile(const char *path, FileData *file, size_t maximum) {
    FILE *input = fopen(path, "rb");
    if (!input) return false;
    bool valid = fseek(input, 0, SEEK_END) == 0;
    long length = valid ? ftell(input) : -1;
    valid = valid && length > 0 && (size_t)length <= maximum && fseek(input, 0, SEEK_SET) == 0;
    uint8_t *data = valid ? malloc((size_t)length) : NULL;
    valid = data && fread(data, 1, (size_t)length, input) == (size_t)length;
    fclose(input);
    if (!valid) {
        free(data);
        return false;
    }
    *file = (FileData){data, (size_t)length, true};
    return true;
}

static uint32_t checksum(uint32_t hash, const uint8_t *data, size_t size) {
    for (size_t i = 0; i < size; i++) hash = (hash ^ data[i]) * 16777619u;
    return hash;
}

static bool verifyFile(const char *path, size_t size, uint32_t expected) {
    FILE *file = fopen(path, "rb");
    if (!file) return false;
    uint8_t buffer[4096];
    size_t total = 0, bytes;
    uint32_t hash = 2166136261u;
    while ((bytes = fread(buffer, 1, sizeof(buffer), file)) > 0) {
        total += bytes;
        hash = checksum(hash, buffer, bytes);
    }
    bool valid = !ferror(file) && total == size && hash == expected;
    fclose(file);
    return valid;
}

static bool writeFile(const char *path, const void *data, size_t size) {
    FILE *file = fopen(path, "wb");
    if (!file) return false;
    bool valid = fwrite(data, 1, size, file) == size;
    if (fclose(file) != 0) valid = false;
    return valid && verifyFile(path, size, checksum(2166136261u, data, size));
}

static bool removeTree(const char *path) {
    DIR *folder = opendir(path);
    if (!folder) return errno == ENOENT;
    struct dirent *entry;
    bool valid = true;
    while (valid && (entry = readdir(folder))) {
        if (!strcmp(entry->d_name, ".") || !strcmp(entry->d_name, "..")) continue;
        char child[512];
        int length = snprintf(child, sizeof(child), "%s/%s", path, entry->d_name);
        struct stat info;
        valid = length > 0 && (size_t)length < sizeof(child) && fileInfo(child, &info) == 0;
        if (valid) valid = S_ISDIR(info.st_mode) ? removeTree(child) : remove(child) == 0;
    }
    closedir(folder);
    return valid && rmdir(path) == 0;
}

static int backupDirectory(const char *path) {
    struct stat info;
    if (fileInfo(path, &info) == 0) return S_ISDIR(info.st_mode);
#ifdef __3DS__
    if (errno < 0 && R_MODULE(errno) == RM_FS && R_SUMMARY(errno) == RS_NOTFOUND) return 0;
#endif
    return errno == ENOENT ? 0 : -1;
}

static bool backupId(const char *name, uint64_t *id) {
    if (!*name || (name[0] == '0' && name[1])) return false;
    for (const char *p = name; *p; p++) if (*p < '0' || *p > '9') return false;
    errno = 0;
    char *end;
    unsigned long long value = strtoull(name, &end, 10);
    if (errno || *end) return false;
    *id = value;
    return true;
}

static bool backupEntry(struct dirent *entry, char *parent, size_t capacity, uint64_t *id) {
    if (!backupId(entry->d_name, id)) return false;
    int length = snprintf(parent, capacity, BACKUPS "/%s", entry->d_name);
    return length > 0 && (size_t)length < capacity;
}

static int emptyBackupDirectory(const char *path) {
    DIR *folder = opendir(path);
    if (!folder) return -1;
    int empty = 1;
    for (;;) {
        errno = 0;
        struct dirent *entry = readdir(folder);
        if (!entry) { if (errno) empty = -1; break; }
        if (strcmp(entry->d_name, ".") && strcmp(entry->d_name, "..")) { empty = 0; break; }
    }
    closedir(folder);
    return empty;
}

static void pruneBackups(const Operation *operation) {
    // Never prune while any operation may still need rollback or recovery.
    if (exists(JOURNAL) != 0) { backupCleanupIncomplete = true; return; }
    if (backupDirectory(BACKUPS) != 1) { backupCleanupIncomplete = true; return; }
    uint64_t latest[HOME_UNKNOWN] = {0};
    bool found[HOME_UNKNOWN] = {0};
    HomeRegion preferredRegion = operationRegion(operation);
    DIR *root = opendir(BACKUPS);
    if (!root) { backupCleanupIncomplete = true; return; }
    bool valid = true;
    for (;;) {
        errno = 0;
        struct dirent *entry = readdir(root);
        if (!entry) { if (errno) valid = false; break; }
        uint64_t id;
        char parent[96], path[160];
        if (!backupEntry(entry, parent, sizeof(parent), &id)) continue;
        int present = backupDirectory(parent);
        if (present < 0) { valid = false; break; }
        if (!present) continue;
        for (HomeRegion region = HOME_USA; region < HOME_UNKNOWN; region++) {
            snprintf(path, sizeof(path), "%s/%s", parent, homeRegionInfo(region)->title);
            present = backupDirectory(path);
            if (present < 0) { valid = false; break; }
            if (!present) continue;
            bool preferred = region == preferredRegion && id == operation->id;
            bool retainedPreferred = region == preferredRegion && found[region] && latest[region] == operation->id;
            if (!found[region] || preferred || (!retainedPreferred && id > latest[region])) {
                latest[region] = id;
                found[region] = true;
            }
        }
        if (!valid) break;
    }
    closedir(root);
    // An unreadable candidate could be the newest: keep everything in that case.
    if (!valid) { backupCleanupIncomplete = true; return; }
    root = opendir(BACKUPS);
    if (!root) { backupCleanupIncomplete = true; return; }
    for (;;) {
        errno = 0;
        struct dirent *entry = readdir(root);
        if (!entry) { if (errno) valid = false; break; }
        uint64_t id;
        char parent[96], path[160];
        if (!backupEntry(entry, parent, sizeof(parent), &id)) continue;
        int present = backupDirectory(parent);
        if (present < 0) { valid = false; continue; }
        if (!present) continue;
        for (HomeRegion region = HOME_USA; region < HOME_UNKNOWN; region++) {
            if (!found[region] || latest[region] == id) continue;
            snprintf(path, sizeof(path), "%s/%s", parent, homeRegionInfo(region)->title);
            present = backupDirectory(path);
            if (present < 0) { valid = false; continue; }
            if (!present) continue;
            if (exists(JOURNAL) != 0) { valid = false; goto done; }
            if (!removeTree(path)) valid = false;
        }
        // Preserve unknown files/regions, and remove only empty operation folders.
        int empty = emptyBackupDirectory(parent);
        if (empty < 0 || (empty && rmdir(parent) != 0)) valid = false;
    }
done:
    closedir(root);
    backupCleanupIncomplete = !valid;
}

static bool operationRead(Operation *operation) {
    FileData file = {0};
    if (!readFile(JOURNAL, &file, sizeof(*operation))) return false;
    bool valid = file.size == sizeof(*operation);
    if (valid) {
        memcpy(operation, file.data, sizeof(*operation));
        valid = operation->magic == 0x50334453 && operation->restore <= 1 &&
                memchr(operation->backup, '\0', sizeof(operation->backup)) &&
                operationRegion(operation) != HOME_UNKNOWN;
    }
    free(file.data);
    return valid;
}

static bool markerMatches(const char *folder, uint64_t id) {
    char path[256];
    snprintf(path, sizeof(path), "%s/" MARKER, folder);
    FILE *file = fopen(path, "rb");
    if (!file) return false;
    uint64_t found;
    bool valid = fread(&found, sizeof(found), 1, file) == 1 && found == id && fgetc(file) == EOF;
    fclose(file);
    return valid;
}

const char *homeRecover(void) {
    backupCleanupIncomplete = false;
    int present = exists(JOURNAL);
    if (present == 0) return NULL;
    if (present < 0) return "Could not read the pending operation";
    Operation operation;
    if (!operationRead(&operation)) return "Invalid installation journal";
    char target[80];
    activePath(target, sizeof(target), operationRegion(&operation));
    int active = exists(target), backup = exists(operation.backup);
    if (active < 0 || backup < 0) return "Could not check the backup";
    bool completed = operation.restore || (active && markerMatches(target, operation.id));
    if (operation.restore) {
        if (active && backup) return "The pending restoration needs review";
        if (active && !backup && rename(target, operation.backup) != 0) return "Could not complete the restoration";
    } else if (!active && backup) {
        if (rename(operation.backup, target) != 0) return "Could not recover the previous HOME patch";
    } else if (active && backup && !markerMatches(target, operation.id)) {
        return "The pending operation needs review";
    }
    if (!removeTree(STAGE)) return "Could not clean up the pending installation";
    if (remove(JOURNAL) != 0) return "Could not close the pending operation";
    // A rollback moved the old patch back into HOME; leave prior backups alone.
    if (completed) pruneBackups(&operation);
    return NULL;
}

static bool operationPrepare(Operation *operation, uint64_t id, bool restore, HomeRegion region) {
    if (!directory("sdmc:/3ds") || !directory("sdmc:/3ds/Pet3DS") ||
        !directory("sdmc:/luma") || !directory("sdmc:/luma/titles") ||
        !directory("sdmc:/luma/backups") || !directory("sdmc:/luma/backups/Pet3DS")) return false;
    *operation = (Operation){.magic = 0x50334453, .restore = restore, .id = id};
    char parent[96];
    snprintf(parent, sizeof(parent), "sdmc:/luma/backups/Pet3DS/%llu", (unsigned long long)id);
    snprintf(operation->backup, sizeof(operation->backup), "%s/%s", parent, homeRegionInfo(region)->title);
    return directory(parent) && exists(operation->backup) == 0;
}

bool homeRestartRequired(void) { return exists(RESTART_PENDING) != 0; }
void homeRestartCompleted(void) { remove(RESTART_PENDING); }
static bool requireRestart(void) {
    const uint32_t version = 2;
    return writeFile(RESTART_PENDING, &version, sizeof(version));
}
static bool codeChanged(HomeRegion region) {
    char folder[80], path[96];
    activePath(folder, sizeof(folder), region);
    snprintf(path, sizeof(path), "%s/code.ips", folder);
    FileData active = {0}, prepared = {0};
    bool same = readFile(path, &active, 16384) && readFile(STAGE "/code.ips", &prepared, 16384) &&
                active.size == prepared.size && !memcmp(active.data, prepared.data, active.size);
    free(active.data); free(prepared.data);
    return !same;
}

static bool journalWrite(const Operation *operation) {
    return writeFile(JOURNAL ".tmp", operation, sizeof(*operation)) &&
           rename(JOURNAL ".tmp", JOURNAL) == 0;
}

const char *homeRestore(uint64_t operationId) {
    return homeRestoreRegion(operationId, HOME_USA);
}

const char *homeRestoreRegion(uint64_t operationId, HomeRegion region) {
    if (region <= HOME_AUTO || region >= HOME_UNKNOWN) return "Select a known HOME region";
    const char *error = homeRecover();
    if (error) return error;
    char target[80];
    activePath(target, sizeof(target), region);
    int active = exists(target);
    if (active < 0) return "Could not access HOME";
    if (active == 0) return NULL;
    Operation operation;
    if (!operationPrepare(&operation, operationId, true, region) || !requireRestart() || !journalWrite(&operation)) return "Could not prepare the backup";
    if (rename(target, operation.backup) != 0) return "Could not back up the current patch";
    if (remove(JOURNAL) != 0) return "Stock restored. Journal cleanup pending";
    pruneBackups(&operation);
    return NULL;
}

static bool unpackTexture(const char *path, FileData *texture) {
    FileData packed = {0};
    if (!readFile(path, &packed, 2 * 1024 * 1024)) return false;
    bool valid = packed.size >= 8 && !memcmp(packed.data, "P3TX", 4);
    uint32_t size = valid ? read32(packed.data + 4) : 0;
    valid = valid && size >= 296 && size <= 1024 * 1024 + 40;
    uint8_t *data = valid ? malloc(size) : NULL;
    valid = data != NULL;
    size_t input = 8, output = 0;
    while (valid && input < packed.size) {
        valid = input + 4 <= packed.size;
        if (!valid) break;
        uint32_t packet = read32(packed.data + input);
        input += 4;
        uint32_t count = packet & 0x7FFFFFFF;
        valid = count > 0 && count <= size - output;
        if (!valid) break;
        if (packet & 0x80000000) {
            memset(data + output, 0, count);
        } else {
            valid = count <= packed.size - input;
            if (!valid) break;
            memcpy(data + output, packed.data + input, count);
            input += count;
        }
        output += count;
    }
    valid = valid && output == size && input == packed.size && !memcmp(data + size - 40, "CLIM", 4);
    free(packed.data);
    if (!valid) {
        free(data);
        return false;
    }
    *texture = (FileData){data, size, true};
    return true;
}

static bool patchLayout(uint8_t *data, size_t size, const Pet *pets, unsigned count, unsigned screen) {
    if (size < 20 || memcmp(data, "CLYT", 4) || read32(data + 12) != size) return false;
    uint16_t sections, header;
    memcpy(&sections, data + 16, 2);
    memcpy(&header, data + 6, 2);
    size_t position = header;
    bool runtimePane = false;
    for (unsigned n = 0; n < sections; n++) {
        if (position + 8 > size) return false;
        uint8_t *pane = data + position;
        uint32_t length = read32(pane + 4);
        if (length < 8 || length > size - position) return false;
        if (!memcmp(pane, "pan1", 4) || !memcmp(pane, "pic1", 4)) {
            runtimePane = length >= 28 && !memcmp(pane + 12, "N_PetRuntime\0", 13);
        }
        if (!memcmp(pane, "usd1", 4) && runtimePane) {
            if (length != HOME_RUNTIME_DATA_OFFSET + sizeof(HomeData)) return false;
            HomeData runtime = {0};
            runtime.settings.magic = 0x50334453;
            runtime.settings.count = count;
            for (unsigned i = 0; i < count; i++) {
                runtime.settings.pets[i] = pets[i].profile;
                if ((pets[i].profile.flags & (PET_AUTO | PET_TILT)) == (PET_AUTO | PET_TILT) && pets[i].profile.speed > 0)
                    runtime.settings.tiltEnabled[pets[i].screen] = 1;
                memcpy(runtime.durations[i], pets[i].durations, sizeof(runtime.durations[i]));
                memcpy(runtime.bounds[i], pets[i].bounds, sizeof(runtime.bounds[i]));
            }
            memcpy(pane + HOME_RUNTIME_DATA_OFFSET, &runtime, sizeof(runtime));
        }
        if (!memcmp(pane, "txl1", 4)) {
            if (length < 12) return false;
            unsigned textures = read32(pane + 8);
            if (textures > (length - 12) / 4) return false;
            for (unsigned i = 0; i < textures; i++) {
                uint32_t nameOffset = 12 + read32(pane + 12 + i * 4);
                if (nameOffset >= length || !memchr(pane + nameOffset, 0, length - nameOffset)) return false;
                char *name = (char *)(pane + nameOffset);
                if (!strncmp(name, "PetAtlas", 8) && name[8] >= '0' && name[8] < '0' + MAX_PETS && !strcmp(name + 9, ".bclim")) {
                    unsigned slot = name[8] - '0';
                    if (slot >= count || pets[slot].screen != screen) memcpy(name, "PetBlank", 8);
                    else {
                        for (unsigned previous = 0; previous < slot; previous++) {
                            if (pets[previous].variant == pets[slot].variant && pets[previous].screen == screen) {
                                name[8] = '0' + previous;
                                break;
                            }
                        }
                    }
                }
            }
        }
        if (length >= 76 && (!memcmp(pane, "pan1", 4) || !memcmp(pane, "pic1", 4)) &&
            !memcmp(pane + 13, "_Pet", 4) && pane[17] >= '0' && pane[17] < '0' + MAX_PETS && pane[18] == 0) {
            unsigned index = pane[17] - '0';
            bool visible = index < count && pets[index].screen == screen;
            if (pane[12] == 'N') pane[8] = (pane[8] & ~1u) | visible;
            if (visible) {
                const PetProfile *profile = &pets[index].profile;
                writeFloat(pane + 68, profile->width);
                writeFloat(pane + 72, profile->height);
                if (pane[12] == 'N') {
                    writeFloat(pane + 60, profile->scale);
                    writeFloat(pane + 64, profile->scale);
                }
            }
        }
        position += length;
    }
    return position == size;
}

static bool entryName(const uint8_t *archive, size_t size, size_t names, uint32_t field, char *name) {
    size_t position = names + (field & 0xFFFFFFu);
    unsigned length = 0;
    while (position + 2 <= size) {
        uint16_t letter;
        memcpy(&letter, archive + position, 2);
        position += 2;
        if (letter == 0) {
            name[length] = 0;
            return true;
        }
        if (letter > 127 || length >= 63) return false;
        name[length++] = letter;
    }
    return false;
}

static bool buildArchive(const Pet *pets, unsigned count, FileData *result) {
    FileData base = {0}, textures[MAX_PETS] = {0};
    if (!readFile("romfs:/home/stock-template.darc", &base, 2 * 1024 * 1024)) return false;
    bool valid = base.size >= 28 && !memcmp(base.data, "darc", 4) && read32(base.data + 12) == base.size;
    uint32_t table = valid ? read32(base.data + 16) : 0;
    uint32_t start = valid ? read32(base.data + 24) : 0;
    valid = valid && table >= 28 && table + 12 <= base.size && start <= base.size;
    uint32_t entries = valid ? read32(base.data + table + 8) : 0;
    valid = valid && entries > 0 && start >= table && entries <= (start - table) / 12;
    size_t names = table + (size_t)entries * 12;
    for (unsigned i = 0; valid && i < count; i++) {
        for (unsigned previous = 0; previous < i; previous++) {
            if (pets[previous].variant == pets[i].variant) {
                textures[i] = (FileData){textures[previous].data, textures[previous].size, false};
                break;
            }
        }
        if (textures[i].data) continue;
        const Variant *variant = &VARIANTS[pets[i].variant];
        char path[128];
        snprintf(path, sizeof(path), "romfs:/native/%s_%s.p3t", variant->species, variant->color);
        valid = unpackTexture(path, &textures[i]);
    }
    size_t maximum = base.size + 128 * entries;
    for (unsigned i = 0; i < count; i++) maximum += textures[i].size;
    valid = valid && maximum < MAX_ARCHIVE;
    uint8_t *output = valid ? calloc(maximum, 1) : NULL;
    valid = output != NULL;
    size_t position = start;
    uint32_t textureOffsets[MAX_PETS] = {0};
    if (valid) memcpy(output, base.data, start);
    for (unsigned i = 0; valid && i < entries; i++) {
        size_t entry = table + i * 12;
        uint32_t field = read32(base.data + entry);
        if (field >> 24) continue;
        uint32_t offset = read32(base.data + entry + 4);
        uint32_t length = read32(base.data + entry + 8);
        valid = offset >= start && offset <= base.size && length <= base.size - offset;
        char name[64];
        valid = valid && entryName(base.data, start, names, field, name);
        if (!valid) break;
        uint8_t *content = base.data + offset;
        int textureSlot = -1;
        if (!strncmp(name, "PetAtlas", 8) && name[8] >= '0' && name[8] < '0' + MAX_PETS && !strcmp(name + 9, ".bclim")) {
            unsigned slot = name[8] - '0';
            if (slot < count) {
                content = textures[slot].data;
                length = textures[slot].size;
                textureSlot = slot;
            }
        }
        if (!strcmp(name, "LncBase_U_00.bclyt")) valid = patchLayout(content, length, pets, count, 1);
        if (!strcmp(name, "LncBtmBtn_02.bclyt")) valid = patchLayout(content, length, pets, count, 0);
        if (textureSlot >= 0) {
            unsigned slot = textureSlot;
            for (unsigned previous = 0; previous < count; previous++) {
                if (textureOffsets[previous] && pets[previous].variant == pets[slot].variant) {
                    textureOffsets[slot] = textureOffsets[previous];
                    break;
                }
            }
            if (textureOffsets[slot]) {
                write32(output + entry + 4, textureOffsets[slot]);
                write32(output + entry + 8, length);
                continue;
            }
        }
        position = (position + 127) & ~(size_t)127;
        valid = valid && length <= maximum - position;
        if (!valid) break;
        write32(output + entry + 4, position);
        write32(output + entry + 8, length);
        if (textureSlot >= 0) textureOffsets[textureSlot] = position;
        memcpy(output + position, content, length);
        position += length;
    }
    free(base.data);
    for (unsigned i = 0; i < count; i++) if (textures[i].owned) free(textures[i].data);
    if (!valid) {
        free(output);
        return false;
    }
    write32(output + 12, position);
    *result = (FileData){output, position, true};
    return true;
}

static bool writeLauncher(const FileData *archive) {
    const char *path = STAGE "/romfs/launcher_LZ.bin";
    FILE *file = fopen(path, "wb");
    if (!file) return false;
    uint32_t header = (uint32_t)archive->size << 8 | 0x11;
    uint32_t hash = checksum(2166136261u, (uint8_t *)&header, 4);
    bool valid = fwrite(&header, 4, 1, file) == 1;
    size_t written = 4;
    int32_t *matches = malloc(4096 * sizeof(*matches));
    if (!matches) valid = false;
    else memset(matches, 0xFF, 4096 * sizeof(*matches));
    size_t position = 0;
    while (valid && position < archive->size) {
        uint8_t packet[33] = {0};
        unsigned used = 1;
        for (int bit = 7; bit >= 0 && position < archive->size; bit--) {
            size_t length = 0, distance = 0;
            if (position + 3 <= archive->size) {
                const uint8_t *key = archive->data + position;
                unsigned bucket = (key[0] * 251u ^ key[1] * 11u ^ key[2]) & 4095;
                int32_t previous = matches[bucket];
                if (previous >= 0 && position - (size_t)previous <= 4096) {
                    distance = position - (size_t)previous;
                    size_t maximum = archive->size - position;
                    if (maximum > 65808) maximum = 65808;
                    while (length < maximum && archive->data[previous + length] == archive->data[position + length]) length++;
                }
            }
            size_t consumed = length >= 3 ? length : 1;
            if (length < 3) packet[used++] = archive->data[position];
            else {
                packet[0] |= 1u << bit;
                distance--;
                if (length <= 16) {
                    packet[used++] = (length - 1) << 4 | distance >> 8;
                    packet[used++] = distance;
                } else if (length <= 272) {
                    length -= 17;
                    packet[used++] = length >> 4;
                    packet[used++] = (length & 15) << 4 | distance >> 8;
                    packet[used++] = distance;
                } else {
                    length -= 273;
                    packet[used++] = 0x10 | length >> 12;
                    packet[used++] = length >> 4;
                    packet[used++] = (length & 15) << 4 | distance >> 8;
                    packet[used++] = distance;
                }
            }
            for (size_t offset = 0; offset < consumed && position + offset + 3 <= archive->size; offset++) {
                const uint8_t *key = archive->data + position + offset;
                unsigned bucket = (key[0] * 251u ^ key[1] * 11u ^ key[2]) & 4095;
                matches[bucket] = position + offset;
            }
            position += consumed;
        }
        valid = fwrite(packet, 1, used, file) == used;
        hash = checksum(hash, packet, used);
        written += used;
    }
    free(matches);
    if (fclose(file) != 0) valid = false;
    return valid && verifyFile(path, written, hash);
}

static bool writeCode(unsigned count, HomeRegion region, bool battery) {
    FileData code = {0};
    char source[128];
    if (battery) snprintf(source, sizeof(source), "romfs:/home/battery/%s/%s",
                          homeRegionInfo(region)->name, count ? "pets.ips" : "code.ips");
    else snprintf(source, sizeof(source), "romfs:/home/%s/native.ips", homeRegionInfo(region)->name);
    if (!readFile(source, &code, 16384)) return false;
    bool valid = code.size >= 8 && !memcmp(code.data, "PATCH", 5) && !memcmp(code.data + code.size - 3, "EOF", 3);
    valid = valid && writeFile(STAGE "/code.ips", code.data, code.size);
    free(code.data);
    return valid;
}

static bool writeBattery(HomeRegion region, bool pets) {
    char source[160], destination[160];
    const char *files[] = {"exheader.bin", "romfs/hud_LZ.bin", "romfs/font/Hud_JP.bcfnt"};
    if (!directory(STAGE "/romfs/font")) return false;
    for (unsigned i = 0; i < sizeof(files) / sizeof(files[0]); i++) {
        snprintf(source, sizeof(source), "romfs:/home/battery/%s/%s", homeRegionInfo(region)->name, files[i]);
        snprintf(destination, sizeof(destination), STAGE "/%s", files[i]);
        FileData data = {0};
        if (!readFile(source, &data, 2 * 1024 * 1024)) return false;
        bool valid = true;
        if (i == 0) {
            uint64_t title = 0;
            if (data.size == 2048) memcpy(&title, data.data + 0x200, sizeof(title));
            valid = data.size == 2048 && title == homeRegionInfo(region)->titleId;
            // The combined engine occupies the rest of the existing text page.
            if (valid && pets) write32(data.data + 0x18, 0x206000);
        }
        valid = valid && writeFile(destination, data.data, data.size);
        free(data.data);
        if (!valid) return false;
    }
    FileData license = {0};
    bool valid = readFile("romfs:/home/battery/LICENSE.md", &license, 65536) &&
                 writeFile(STAGE "/BATTERY-LICENSE.txt", license.data, license.size);
    free(license.data);
    return valid;
}

const char *homeApply(const Pet *pets, unsigned count, uint64_t operationId) {
    return homeApplyOptions(pets, count, operationId, HOME_USA, false);
}

const char *homeApplyOptions(const Pet *pets, unsigned count, uint64_t operationId,
                             HomeRegion region, bool battery) {
    if (count > MAX_PETS) return "Invalid pet count";
    if (region <= HOME_AUTO || region >= HOME_UNKNOWN) return "Select a known HOME region";
    const HomeRegionInfo *profile = homeRegionInfo(region);
    if (count && !profile->pets) return "Pet patches are supported for USA, EUR and JPN";
    if (battery && !profile->battery) return "Battery percentage is supported for USA, EUR and JPN";
    if (count && battery && !profile->combined) return "EUR currently supports pets or battery separately. Disable one in HOME settings";
    if (count == 0 && !battery) return homeRestoreRegion(operationId, region);
    const char *error = homeRecover();
    if (error) return error;
    for (unsigned i = 0; i < count; i++) {
        if (pets[i].variant >= VARIANT_COUNT || pets[i].profile.frameCount == 0 ||
            pets[i].profile.scale != pets[i].scale || pets[i].profile.scale < 1 || pets[i].profile.scale > 2) {
            return "Invalid pet selection";
        }
    }
    Operation operation;
    if (!operationPrepare(&operation, operationId, false, region)) return "Could not prepare the backup";
    if (!removeTree(STAGE) || !directory(STAGE) || !directory(STAGE "/romfs")) return "Could not prepare files";
    if (!writeFile(STAGE "/" MARKER, &operationId, sizeof(operationId))) return "Could not write the operation ID";
    FileData archive = {0};
    bool valid = !count || (buildArchive(pets, count, &archive) && writeLauncher(&archive));
    free(archive.data);
    if (!valid || !writeCode(count, region, battery) ||
        (battery && !writeBattery(region, count != 0))) return "Could not generate the patch";
    if (codeChanged(region) && !requireRestart()) return "Could not record the required HOME engine restart";
    FileData credits = {0};
    valid = readFile("romfs:/home/PET-CREDITS.txt", &credits, HOME_MAX_CREDITS) &&
            writeFile(STAGE "/PET-CREDITS.txt", credits.data, credits.size);
    free(credits.data);
    if (!valid || !journalWrite(&operation)) return "Could not save the installation";
    char target[80];
    activePath(target, sizeof(target), region);
    int active = exists(target);
    if (active < 0 || (active && rename(target, operation.backup) != 0)) return "Could not back up the previous HOME patch";
    if (rename(STAGE, target) != 0) {
        if (active) rename(operation.backup, target);
        return "Could not activate the patch";
    }
    if (remove(JOURNAL) != 0) return "Patch applied. Journal cleanup pending";
    pruneBackups(&operation);
    return NULL;
}
