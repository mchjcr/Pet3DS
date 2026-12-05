#include "storage.h"

#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>

static char message[192];

void storageClearError(void) { message[0] = '\0'; }

const char *storageError(void) {
    return message[0] ? message : "Could not save the configuration to the SD card.";
}

bool storageFail(const char *operation, const char *path, int error) {
    if (error == 0) error = EIO;
    if (error > 0) snprintf(message, sizeof(message), "%s\n%s\n%s (errno %d)",
                            operation, path, strerror(error), error);
    else snprintf(message, sizeof(message), "%s\n%s\nFS error 0x%08lX", operation, path,
                  (unsigned long)(uint32_t)error);
    return false;
}

bool storageDirectory(const char *path) {
    struct stat info;
    // Check existing directories first: 3DS FS can return native Result values
    // in errno, so mkdir failure does not always compare equal to EEXIST.
    if (stat(path, &info) == 0) {
        return S_ISDIR(info.st_mode) || storageFail("Not a directory", path, ENOTDIR);
    }
    if (mkdir(path, 0777) == 0) return true;
    int error = errno;
    if (stat(path, &info) == 0 && S_ISDIR(info.st_mode)) return true;
    return storageFail("Could not create directory", path, error);
}

static int regularFile(const char *path) {
    struct stat info;
    if (stat(path, &info) == 0) {
        if (S_ISREG(info.st_mode)) return 1;
        storageFail("Not a regular file", path, EISDIR);
        return -1;
    }
    if (errno == ENOENT) return 0;
    storageFail("Could not inspect file", path, errno);
    return -1;
}

bool storageReplace(const char *temporary, const char *path, const char *backup) {
    int previous = regularFile(path);
    if (previous < 0) return false;
    if (previous) {
        int saved = regularFile(backup);
        if (saved < 0) return false;
        if (saved && remove(backup) != 0) return storageFail("Could not replace backup", backup, errno);
        if (rename(path, backup) != 0) return storageFail("Could not back up configuration", path, errno);
    }
    // Destination is absent, avoiding libctru's delete-and-replace rename path.
    if (rename(temporary, path) == 0) {
        if (previous) remove(backup);
        return true;
    }
    int error = errno;
    if (previous && rename(backup, path) != 0) {
        return storageFail("Save failed; previous configuration kept in", backup, errno);
    }
    return storageFail("Could not activate saved configuration", path, error);
}
