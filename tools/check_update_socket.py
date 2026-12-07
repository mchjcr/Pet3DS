"""Exercise production connection code with SOC-style completion and failures."""
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def main():
    text = (ROOT / "source/update_net.c").read_text()
    diagnostics = text[text.index("static char transportError"):text.index("static uint64_t networkMilliseconds")]
    progress = text[text.index("static char progressLabel"):text.index("static const char *fail")]
    waiting = text[text.index("static int socketWait"):text.index("static int tlsSend")]
    connect = text[text.index("static int connectHost"):text.index("static bool line")]
    harness = r'''
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <time.h>
#include <netdb.h>
#include <sys/socket.h>
#include <mbedtls/ssl.h>
#include <assert.h>
#include "update.h"
static int scenario, closed, freed, queried, polls, pulses, bufferRequests;
static bool cancelled;
static UpdateProgress callback;
static void *callbackContext;
static uint64_t networkMilliseconds(void) { static uint64_t ticks; return ticks += 100; }
static void startupTrace(const char *s) { (void)s; }
static bool fakeProgress(void *context, const char *label, uint32_t done, uint32_t total) {
    (void)context;
    assert(!strcmp(label, "Downloading update") && done == 123456 && total == 28611520);
    pulses++;
    return scenario != 7;
}
static int fakeSleep(const struct timespec *a, struct timespec *b) { (void)a;(void)b;return 0; }
static void fakeSleepThread(int64_t delay) { assert(delay > 0); }
static int fakePoll(struct pollfd *fds, nfds_t count, int timeout) {
    assert(count == 1 && timeout == 0);
    if (scenario == 5) { errno = EIO; return -1; }
    if (scenario == 6 || scenario == 7) return 0;
    if (scenario == 9 && ++polls <= 3) return 0;
    fds->revents = POLLOUT; return 1;
}
static int fakeResolve(const char *host, const char *port, const struct addrinfo *hints, struct addrinfo **result) {
    assert(!strcmp(host, "api.github.com") && !strcmp(port, "443") && hints->ai_family == AF_INET);
    if (scenario == 1) return EAI_NONAME;
    static struct sockaddr address;
    static struct addrinfo info;
    info = (struct addrinfo){.ai_family = AF_INET, .ai_socktype = SOCK_STREAM, .ai_addr = &address, .ai_addrlen = sizeof(address)};
    *result = &info; return 0;
}
static void fakeFree(struct addrinfo *a) { assert(a);freed++; }
static int fakeSocket(int family, int type, int protocol) {
    (void)family;(void)type;(void)protocol;
    if (scenario == 2) { errno = ENOBUFS;return -1; } return 3;
}
static int fakeFcntl(int fd, int command, int flags) {
    assert(fd == 3);
    if (command == F_SETFL) assert(flags & O_NONBLOCK);
    return 0;
}
static int fakeConnect(int fd, const struct sockaddr *a, socklen_t size) {
    (void)a;(void)size;assert(fd == 3);
    assert(bufferRequests == 2);
    errno = scenario == 3 ? ECONNREFUSED : scenario == 8 ? EWOULDBLOCK : EINPROGRESS;
    return -1;
}
static int fakeSetOption(int fd, int level, int option, const void *value, socklen_t length) {
    assert(fd == 3 && level == SOL_SOCKET && (option == SO_RCVBUF || option == SO_SNDBUF));
    assert(length == sizeof(int) && *(const int *)value == 48 * 1024);
    bufferRequests++;
    if (scenario == 10) { errno = ENOPROTOOPT; return -1; }
    return 0;
}
static int fakeOption(int fd, int level, int option, void *value, socklen_t *length) {
    assert(fd == 3 && level == SOL_SOCKET && option == SO_ERROR && *length == sizeof(int));
    queried++;
#ifdef __3DS__
    *(int *)value = -26;
#else
    *(int *)value = scenario == 4 ? ECONNREFUSED : 0;
#endif
    // A nonnegative SOC return is successful; only SO_ERROR indicates failure.
    return sizeof(int);
}
static int fakeClose(int fd) { assert(fd == 3);closed++;return 0; }
#define poll fakePoll
#define nanosleep fakeSleep
#define getaddrinfo fakeResolve
#define freeaddrinfo fakeFree
#define socket fakeSocket
#define fcntl fakeFcntl
#define connect fakeConnect
#define getsockopt fakeOption
#define setsockopt fakeSetOption
#define close fakeClose
#define svcSleepThread fakeSleepThread
'''
    cases = r'''
int main(void) {
    for (scenario = 0; scenario <= 10; scenario++) {
        closed = freed = queried = polls = pulses = bufferRequests = 0;cancelled = false;transportError[0] = 0;
        callback = NULL;assert(progress("Downloading update", 123456, 28611520));callback = fakeProgress;
        int fd = connectHost("api.github.com");
        bool success = scenario == 0 || scenario == 8 || scenario == 9 || scenario == 10;
#ifdef __3DS__
        // The real 3DS SO_ERROR=-26 must not cause rejection after readiness.
        success = success || scenario == 4;
        assert(queried == 0);
#endif
        if (success) {
            assert(fd == 3 && closed == 0 && freed == 1 && !transportError[0]);
            fakeClose(fd);
            if (scenario == 9) assert(pulses == 3);
        } else {
            assert(fd == -1);
            assert(closed == (scenario > 2 ? 1 : 0));
            assert(freed == (scenario == 1 ? 0 : 1));
            assert(scenario == 7 ? cancelled : transportError[0] != 0);
        }
    }
    (void)fakeSleep; (void)fakeSleepThread; (void)fakeOption;
    puts("Production TCP: SOC completion, errors, timeout, cancellation, cleanup and preserved download progress passed");
}
'''
    with tempfile.TemporaryDirectory(prefix="pet3ds-socket-check-") as directory:
        path = Path(directory)
        (path / "check.c").write_text(harness + progress + diagnostics + waiting + connect + cases)
        for platform in ([], ["-D__3DS__"]):
            subprocess.run(["cc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-fsanitize=address,undefined",
                            *platform, "-I", str(ROOT / "build/tls/mbedtls-3.6.5/include"),
                            "-I", str(ROOT / "include"),
                            str(path / "check.c"), "-o", str(path / "check")], check=True)
            subprocess.run([str(path / "check")], check=True)


if __name__ == "__main__":
    main()
