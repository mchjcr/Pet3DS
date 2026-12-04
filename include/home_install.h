#pragma once

#include "pets.h"

const char *homeRecover(void);
const char *homeApply(const Pet *pets, unsigned count, uint64_t operationId);
const char *homeRestore(uint64_t operationId);
