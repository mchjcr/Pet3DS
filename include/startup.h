#pragma once
#ifdef PET3DS_STARTUP_TEST
void startupTrace(const char *stage);
#else
static inline void startupTrace(const char *stage) { (void)stage; }
#endif
