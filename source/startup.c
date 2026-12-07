#include "startup.h"
#ifdef PET3DS_STARTUP_TEST
#include <stdio.h>
#include <stdbool.h>
#include <sys/stat.h>
static bool first = true;
void startupTrace(const char *stage) {
    // Close each entry so a process exception leaves its last completed stage.
    // Diagnostics must never replace a user's config or prevent normal startup.
    if (first) {
        mkdir("sdmc:/3ds", 0777);
        mkdir("sdmc:/3ds/Pet3DS", 0777);
    }
    FILE *file = fopen("sdmc:/3ds/Pet3DS/startup.log", first ? "w" : "a");
    if (file) { fprintf(file, "%s\n", stage); fclose(file); }
    first = false;
}
#endif
