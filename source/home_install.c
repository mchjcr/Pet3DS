#include "home_install.h"
#include "home_profile.h"
#include "catalogue.h"

#include <dirent.h>
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

#define STAGE "sdmc:/luma/titles/Pet3DS-stage"
#define JOURNAL "sdmc:/3ds/Pet3DS/home-operation.bin"
#define MARKER "PET3DS.id"
#define MAX_ARCHIVE 0xFFFFFFu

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
    return errno == ENOENT ? 0 : -1;
}

static bool directory(const char *path) {
    if (mkdir(path, 0777) == 0) return true;
    struct stat info;
    return errno == EEXIST && stat(path, &info) == 0 && S_ISDIR(info.st_mode);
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
        valid = length > 0 && (size_t)length < sizeof(child) && stat(child, &info) == 0;
        if (valid) valid = S_ISDIR(info.st_mode) ? removeTree(child) : remove(child) == 0;
    }
    closedir(folder);
    return valid && rmdir(path) == 0;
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
    int present = exists(JOURNAL);
    if (present == 0) return NULL;
    if (present < 0) return "Could not read the pending operation";
    Operation operation;
    if (!operationRead(&operation)) return "Invalid installation journal";
    char target[80];
    activePath(target, sizeof(target), operationRegion(&operation));
    int active = exists(target), backup = exists(operation.backup);
    if (active < 0 || backup < 0) return "Could not check the backup";
    if (operation.restore) {
        if (active && !backup && rename(target, operation.backup) != 0) return "Could not complete the restoration";
    } else if (!active && backup) {
        if (rename(operation.backup, target) != 0) return "Could not recover the previous HOME patch";
    } else if (active && backup && !markerMatches(target, operation.id)) {
        return "The pending operation needs review";
    }
    if (!removeTree(STAGE)) return "Could not clean up the pending installation";
    if (remove(JOURNAL) != 0) return "Could not close the pending operation";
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
    if (!operationPrepare(&operation, operationId, true, region) || !journalWrite(&operation)) return "Could not prepare the backup";
    if (rename(target, operation.backup) != 0) return "Could not back up the current patch";
    if (remove(JOURNAL) != 0) return "Stock restored. Journal cleanup pending";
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
            for (unsigned i = 0; i < count; i++) {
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

static bool ipsRecord(FILE *file, uint32_t address, const void *data, uint16_t size) {
    uint32_t offset = address - 0x100000;
    uint8_t header[] = {offset >> 16, offset >> 8, offset, size >> 8, size};
    return fwrite(header, 1, 5, file) == 5 && fwrite(data, 1, size, file) == size;
}

static bool writeCode(const Pet *pets, unsigned count, HomeRegion region, bool battery) {
    FileData code = {0};
    char source[128];
    if (battery) snprintf(source, sizeof(source), "romfs:/home/battery/%s/%s",
                          homeRegionInfo(region)->name, count ? "pets.ips" : "code.ips");
    else snprintf(source, sizeof(source), "romfs:/home/%s/native.ips", homeRegionInfo(region)->name);
    if (!readFile(source, &code, 16384)) return false;
    bool valid = code.size >= 8 && !memcmp(code.data, "PATCH", 5) && !memcmp(code.data + code.size - 3, "EOF", 3);
    HomeSettings settings = {.magic = 0x50334453, .count = count};
    for (unsigned i = 0; i < count; i++) {
        settings.pets[i] = pets[i].profile;
        if ((pets[i].profile.flags & (PET_AUTO | PET_TILT)) == (PET_AUTO | PET_TILT) && pets[i].profile.speed > 0) {
            settings.tiltEnabled[pets[i].screen] = 1;
        }
    }
    FILE *file = valid ? fopen(STAGE "/code.ips", "wb") : NULL;
    valid = file && fwrite(code.data, 1, code.size - 3, file) == code.size - 3 &&
            (!count || ipsRecord(file, HOME_SETTINGS_ADDRESS, &settings, sizeof(settings))) &&
            fwrite("EOF", 1, 3, file) == 3;
    if (file && fclose(file) != 0) valid = false;
    FileData saved = {0};
    valid = valid && readFile(STAGE "/code.ips", &saved, 16384) &&
            saved.size == code.size + (count ? 5 + sizeof(settings) : 0);
    if (valid) {
        size_t offset = code.size - 3;
        valid = !memcmp(saved.data, code.data, offset) &&
                !memcmp(saved.data + saved.size - 3, "EOF", 3) &&
                (!count || !memcmp(saved.data + offset + 5, &settings, sizeof(settings)));
    }
    free(code.data);
    free(saved.data);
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
    if (!valid || !writeCode(pets, count, region, battery) ||
        (battery && !writeBattery(region, count != 0))) return "Could not generate the patch";
    FileData credits = {0};
    valid = readFile("romfs:/home/PET-CREDITS.txt", &credits, 65536) &&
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
    return NULL;
}
