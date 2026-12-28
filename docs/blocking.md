# Blocking offload pool

`brt_blocking.Pool` owns dedicated OS threads. Obtain a `Client` from
the pool and share clients explicitly with `Client.share`. Release each
reference with `Client.release`. The capacity bounds queued, running and
completed-but-unclaimed requests together. A full pool rejects submissions
with `Error.Full`. The pool duplicates each submitted descriptor and owns a
copy of the write data.

Use `Client.wake_fd` with an event loop while the pool is alive. Drain the
eventfd using `Client.drain_wake`, then call `Client.take` until it returns
None. A wake can represent multiple completions. Cancellation skips queued
work. A running syscall cannot safely be interrupted, so its actual result
is retained and marked cancelled when cancellation was requested. Cancellation
does not undo side effects. Close stops submissions, cancels queued work,
joins all workers and releases retained results. A running blocking syscall
can delay close. Ensure streams are unblocked before closing the pool.

For reads and writes, `Completion.result` is the number of bytes transferred.
A flush returns zero on success. A worker syscall failure returns -1 without
a separate errno. A request cancelled before execution returns -125.
Check `Completion.cancelled` separately to detect cancellation during a call.

The default `blocking_demo.main` silently checks file I/O on one worker.
`--stress` uses four workers, blocked pipe reads, backpressure, cancellation,
completion wakeups, and file I/O. JSON fields are `completed`, `cancelled`,
`full`, `wake`, and `valid`.

## Standard library boundary

The pool uses standard OS threads and shared mutexes directly. Its dedicated workers and bounded completion tickets remain local. The package has no dependency on the asynchronous ring.
