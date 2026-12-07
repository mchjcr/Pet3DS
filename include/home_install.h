#pragma once
#define HOME_MAX_CREDITS 131072u

#include "pets.h"
#include "home_options.h"

const char *homeRecover(void);
bool homeBackupCleanupPending(void);
bool homeRestartRequired(void);
void homeRestartCompleted(void);
const char *homeApply(const Pet *pets, unsigned count, uint64_t operationId);
const char *homeRestore(uint64_t operationId);
const char *homeApplyOptions(const Pet *pets, unsigned count, uint64_t operationId,
                             HomeRegion region, bool battery);
const char *homeRestoreRegion(uint64_t operationId, HomeRegion region);
