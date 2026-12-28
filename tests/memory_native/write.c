// One request at a time, confined to the native test process. The control
// block stays here. Blood owns the payload throughout the asynchronous write.
#define _GNU_SOURCE
#include <aio.h>
#include <errno.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <unistd.h>

static struct aiocb op;
static int fd = -1;

int32_t probe_submit(const uint8_t *data, size_t size, uint64_t expected_address) {
    if (fd != -1 || size != 32 || (uintptr_t)data != expected_address) return -1;
    fd = memfd_create("brt-memory-test", MFD_CLOEXEC);
    if (fd == -1) return -1;
    memset(&op, 0, sizeof op);
    op.aio_fildes = fd;
    op.aio_buf = (void *)data;
    op.aio_nbytes = size;
    op.aio_sigevent.sigev_notify = SIGEV_NONE;
    if (aio_write(&op) == 0) return 0;
    close(fd);
    fd = -1;
    return -1;
}

int32_t probe_cancel(void) {
    int rc = aio_cancel(fd, &op);
    return rc == AIO_CANCELED || rc == AIO_NOTCANCELED || rc == AIO_ALLDONE ? 0 : -1;
}

// Return 1 for a verified write, 2 for confirmed cancellation. A test process
// with an indeterminate completion must never return the payload to its pool.
int32_t probe_reap(void) {
    const struct aiocb *list[] = {&op};
    int status;
    while ((status = aio_error(&op)) == EINPROGRESS) {
        if (aio_suspend(list, 1, NULL) != 0 && errno != EINTR) abort();
    }
    if (status < 0) abort();
    ssize_t n = aio_return(&op);
    int32_t result = -1;
    if (status == ECANCELED && n == -1) result = 2;
    if (status == 0 && n == 32) {
        const uint8_t expected[32] = "hello";
        uint8_t actual[32];
        if (pread(fd, actual, sizeof actual, 0) == 32 &&
            memcmp(actual, expected, sizeof actual) == 0) result = 1;
    }
    op.aio_buf = NULL;
    close(fd);
    fd = -1;
    return result;
}
