#include <3ds.h>
#include <stdio.h>
#include <string.h>
#include "update.h"

// Like 3dsDL, give the TLS check its own stack and keep all GPU/HID work
// on the main thread. The worker only publishes progress and the result.
#define UPDATE_THREAD_STACK (256 * 1024)
typedef struct {
    LightLock lock;
    bool install, cancelled, done;
    UpdateRelease release;
    const char *launcher;
    char label[96], error[192];
    uint32_t received, total;
} UpdateJob;
static char workerError[192];

static bool workerProgress(void *context, const char *label, uint32_t received, uint32_t total) {
    UpdateJob *job = context;
    LightLock_Lock(&job->lock);
    snprintf(job->label, sizeof(job->label), "%s", label);
    job->received = received;
    job->total = total;
    bool keepRunning = !job->cancelled;
    LightLock_Unlock(&job->lock);
    return keepRunning;
}

static void worker(void *context) {
    UpdateJob *job = context;
    const char *error = job->install ?
        updateInstall(&job->release, job->launcher, workerProgress, job) :
        updateCheck(&job->release, workerProgress, job);
    LightLock_Lock(&job->lock);
    snprintf(job->error, sizeof(job->error), "%s", error ? error : "");
    job->done = true;
    LightLock_Unlock(&job->lock);
}

static const char *run(UpdateRelease *release, bool install, const char *launcher,
                       UpdateProgress progress, void *context) {
    UpdateJob job = {.install = install, .launcher = launcher};
    if (install) job.release = *release;
    LightLock_Init(&job.lock);
    snprintf(job.label, sizeof(job.label), "%s", install ? "Preparing update" : "Checking for updates");
    s32 priority = 0x30;
    svcGetThreadPriority(&priority, CUR_THREAD_HANDLE);
    if (priority < 0x3f) priority += 1;
    else priority = 0x3f;
    bool new3ds = false;
    APT_CheckNew3DS(&new3ds);
    if (new3ds) osSetSpeedupEnable(true);
    Thread thread = new3ds ? threadCreate(worker, &job, UPDATE_THREAD_STACK, priority, 2, false) : NULL;
    if (!thread) thread = threadCreate(worker, &job, UPDATE_THREAD_STACK, priority, -2, false);
    if (!thread) {
        if (new3ds) osSetSpeedupEnable(false);
        return "Could not start the update worker. The installed app was kept.";
    }
    while (true) {
        char label[96]; uint32_t received, total; bool done;
        LightLock_Lock(&job.lock);
        done = job.done;
        memcpy(label, job.label, sizeof(label));
        received = job.received; total = job.total;
        LightLock_Unlock(&job.lock);
        if (done) break;
        if (progress && !progress(context, label, received, total)) {
            LightLock_Lock(&job.lock);
            job.cancelled = true;
            LightLock_Unlock(&job.lock);
        }
        svcSleepThread(10000000);
    }
    threadJoin(thread, U64_MAX);
    threadFree(thread);
    if (new3ds) osSetSpeedupEnable(false);
    snprintf(workerError, sizeof(workerError), "%s", job.error);
    if (!workerError[0] && !install) *release = job.release;
    return workerError[0] ? workerError : NULL;
}

const char *updateCheckThreaded(UpdateRelease *release, UpdateProgress progress, void *context) {
    return run(release, false, NULL, progress, context);
}
const char *updateInstallThreaded(const UpdateRelease *release, const char *launcher,
                                  UpdateProgress progress, void *context) {
    UpdateRelease copy = *release;
    return run(&copy, true, launcher, progress, context);
}
