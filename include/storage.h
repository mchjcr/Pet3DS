#pragma once

#include <stdbool.h>

void storageClearError(void);
const char *storageError(void);
bool storageFail(const char *operation, const char *path, int error);
bool storageDirectory(const char *path);
bool storageReplace(const char *temporary, const char *path, const char *backup);
