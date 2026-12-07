"""Verify worker cancellation and that progress callbacks stay on the UI thread."""
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
HEADER = r'''
#pragma once
#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>
#include <pthread.h>
typedef int32_t s32;
typedef pthread_mutex_t LightLock;
typedef struct MockThread *Thread;
#define CUR_THREAD_HANDLE 0
#define U64_MAX UINT64_MAX
void LightLock_Init(LightLock *lock);
void LightLock_Lock(LightLock *lock);
void LightLock_Unlock(LightLock *lock);
int svcGetThreadPriority(s32 *priority,int handle);
int APT_CheckNew3DS(bool *value);
void osSetSpeedupEnable(bool enable);
void svcSleepThread(int64_t ns);
Thread threadCreate(void (*entry)(void *),void *context,size_t stack,int priority,int core,bool detached);
void threadJoin(Thread thread,uint64_t timeout);
void threadFree(Thread thread);
'''
HARNESS = r'''
#define _DARWIN_C_SOURCE
#include <3ds.h>
#include "update.h"
#include <assert.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include <time.h>
struct MockThread { pthread_t id; void (*entry)(void *); void *context; };
static pthread_t mainThread;
static bool createFailure,new3ds,coreFailure,boost;
static unsigned coreAttempts,boosts;
int APT_CheckNew3DS(bool *value){*value=new3ds;return 0;}
void osSetSpeedupEnable(bool enable){assert(enable!=boost);boost=enable;boosts++;}
static unsigned checks,installs,joins;
void LightLock_Init(LightLock *lock) { assert(!pthread_mutex_init(lock,NULL)); }
void LightLock_Lock(LightLock *lock) { assert(!pthread_mutex_lock(lock)); }
void LightLock_Unlock(LightLock *lock) { assert(!pthread_mutex_unlock(lock)); }
int svcGetThreadPriority(s32 *priority,int handle) { (void)handle;*priority=0x30;return 0; }
void svcSleepThread(int64_t ns) { struct timespec t={ns/1000000000,ns%1000000000};nanosleep(&t,NULL); }
static void *entry(void *arg) { struct MockThread *t=arg;t->entry(t->context);return NULL; }
Thread threadCreate(void (*fn)(void *),void *context,size_t stack,int priority,int core,bool detached) {
    assert(stack==256*1024 && priority==0x31 && (core==-2 || core==2) && !detached);
    if(core==2){assert(new3ds && boost);coreAttempts++;if(coreFailure)return NULL;}
    if(createFailure)return NULL;
    Thread t=calloc(1,sizeof(*t));assert(t);t->entry=fn;t->context=context;
    pthread_attr_t attr;assert(!pthread_attr_init(&attr));assert(!pthread_attr_setstacksize(&attr,stack));
    assert(!pthread_create(&t->id,&attr,entry,t));pthread_attr_destroy(&attr);return t;
}
void threadJoin(Thread t,uint64_t timeout) { assert(timeout==UINT64_MAX);assert(!pthread_join(t->id,NULL));joins++; }
void threadFree(Thread t) { free(t); }
static const char *backend(UpdateProgress fn,void *context) {
    assert(!pthread_equal(mainThread,pthread_self()));
    for(unsigned i=0;i<20;i++) {
        if(!fn(context,"network progress",i,20))return "cancelled";
        svcSleepThread(1000000);
    }
    return NULL;
}
const char *updateCheck(UpdateRelease *release,UpdateProgress fn,void *context) {
    checks++;const char *error=backend(fn,context);
    if(!error){strcpy(release->version,"1.0.6");release->cia.size=123;}return error;
}
const char *updateInstall(const UpdateRelease *release,const char *path,UpdateProgress fn,void *context) {
    assert(release->cia.size==123 && !strcmp(path,"sdmc:/3ds/app.3dsx"));installs++;return backend(fn,context);
}
typedef struct { bool cancel;unsigned callbacks; } Ui;
static bool uiProgress(void *context,const char *label,uint32_t done,uint32_t total) {
    Ui *ui=context;(void)label;(void)done;(void)total;
    assert(pthread_equal(mainThread,pthread_self()));ui->callbacks++;return !ui->cancel;
}
int main(void) {
    mainThread=pthread_self();UpdateRelease release={0};Ui ui={0};
    assert(!updateCheckThreaded(&release,uiProgress,&ui));assert(checks==1 && joins==1 && ui.callbacks>0 && release.cia.size==123);
    ui.cancel=true;const char *error=updateCheckThreaded(&release,uiProgress,&ui);assert(error && !strcmp(error,"cancelled") && joins==2);
    ui.cancel=false;assert(!updateInstallThreaded(&release,"sdmc:/3ds/app.3dsx",uiProgress,&ui));assert(installs==1 && joins==3);
    createFailure=true;assert(updateCheckThreaded(&release,uiProgress,&ui));assert(checks==2 && joins==3);
    createFailure=false;new3ds=true;
    assert(!updateCheckThreaded(&release,uiProgress,&ui));assert(coreAttempts==1 && boosts==2 && !boost);
    coreFailure=true;assert(!updateCheckThreaded(&release,uiProgress,&ui));assert(coreAttempts==2 && boosts==4 && !boost);
    createFailure=true;assert(updateCheckThreaded(&release,uiProgress,&ui));assert(coreAttempts==3 && boosts==6 && !boost);
    puts("Update worker: UI-thread progress, cancellation, result handoff, installation and creation failure passed");
}
'''
def main():
    with tempfile.TemporaryDirectory(prefix="pet3ds-worker-check-") as directory:
        path=Path(directory)
        (path/"3ds.h").write_text(HEADER)
        (path/"check.c").write_text(HARNESS)
        subprocess.run(["cc","-std=c11","-pthread","-Wall","-Wextra","-Werror","-fsanitize=address,undefined",
            "-I",str(path),"-I",str(ROOT/"include"),str(path/"check.c"),str(ROOT/"source/update_worker.c"),
            "-o",str(path/"check")],check=True)
        subprocess.run([str(path/"check")],check=True)
if __name__=="__main__":main()
