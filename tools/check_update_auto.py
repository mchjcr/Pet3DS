"""Verify offline startup is skipped and automatic network errors stay quiet."""
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def main():
    network = (ROOT / "source/update_net.c").read_text()
    available = network[network.index("bool updateNetworkAvailable"):network.index("mbedtls_ms_time_t mbedtls_ms_time")]
    source = (ROOT / "source/main.c").read_text()
    check = source[source.index("static void checkUpdate"):source.index("static void detectHome")]
    harness = r'''
#include "update.h"
#include "app_version.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
typedef unsigned u32;
typedef int Result;
#define R_FAILED(x) ((x)<0)
#define R_SUCCEEDED(x) ((x)>=0)
typedef enum { UI_LIST, UI_MESSAGE, UI_UPDATES, UI_UPDATE_PROMPT } UiMode;
typedef struct { bool busy,updateAvailable; UiMode mode; char updateVersion[32]; } UiState;
static UpdateRelease availableUpdate;
static int initError,readError,exits,checks,draws,messages,errors;
static unsigned wifiStatus;
static const char *backendError,*newest="0.0.0";
static int acInit(void) { return initError; }
static int ACU_GetStatus(unsigned *status) { *status=wifiStatus;return readError; }
static void acExit(void) { exits++; }
static void startupTrace(const char *label) { (void)label; }
static bool updateProgress(void *context,const char *label,uint32_t done,uint32_t total) {
    (void)context;(void)label;(void)done;(void)total;return true;
}
static void uiMessage(UiState *ui,const char *title,const char *text) {
    (void)text;messages++;if(!strcmp(title,"Update check"))errors++;ui->mode=UI_MESSAGE;
}
static void uiGpuDraw(UiState *ui) { (void)ui;draws++; }
const char *updateCheckThreaded(UpdateRelease *release,UpdateProgress fn,void *context) {
    (void)fn;(void)context;checks++;snprintf(release->version,sizeof(release->version),"%s",newest);return backendError;
}
static void reset(void) { checks=draws=messages=errors=exits=0; }
'''
    cases = r'''
int main(void) {
    UiState ui={.mode=UI_LIST};
    wifiStatus=1;checkUpdate(&ui,true);assert(!checks && !draws && !messages && exits==1 && ui.mode==UI_LIST);
    reset();wifiStatus=3;initError=-1;checkUpdate(&ui,true);assert(!checks && !messages && !exits);initError=0;
    reset();readError=-1;checkUpdate(&ui,true);assert(!checks && !messages && exits==1);readError=0;
    reset();backendError="No internet";checkUpdate(&ui,true);assert(checks==1 && !errors && ui.mode==UI_LIST && !ui.busy);
    reset();checkUpdate(&ui,false);assert(checks==1 && errors==1 && ui.mode==UI_MESSAGE && !ui.busy);
    reset();backendError=NULL;ui.mode=UI_LIST;checkUpdate(&ui,true);assert(checks==1 && !ui.updateAvailable && ui.mode==UI_LIST);
    reset();newest=PET3DS_VERSION;checkUpdate(&ui,true);assert(checks==1 && !ui.updateAvailable && ui.mode==UI_LIST);
    unsigned major,minor,patch;assert(sscanf(PET3DS_VERSION,"%u.%u.%u",&major,&minor,&patch)==3);
    char future[32];snprintf(future,sizeof(future),"%u.%u.%u",major,minor,patch+1);
    reset();newest=future;checkUpdate(&ui,true);assert(checks==1 && ui.updateAvailable && ui.mode==UI_UPDATE_PROMPT);
    puts("Automatic updates: offline skip, AC failures, silent internet errors, manual explanation and confirmation passed");
}
'''
    with tempfile.TemporaryDirectory(prefix="pet3ds-auto-check-") as directory:
        path = Path(directory)
        (path / "check.c").write_text(harness + available + check + cases)
        subprocess.run(["cc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-fsanitize=address,undefined",
                        "-I", str(ROOT / "include"), str(path / "check.c"),
                        str(ROOT / "source/update.c"), "-o", str(path / "check")], check=True)
        subprocess.run([str(path / "check")], check=True)


if __name__ == "__main__":
    main()
