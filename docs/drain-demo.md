# Strict drain demonstration

Run the built `asyncio_demo.main` with `--drain-strict` on Linux x86-64
with io_uring available. The demo submits a read on an empty blocking pipe,
waits for a 20 ms deadline, then writes five bytes and retries the drain
with a one-second deadline. It checks the retained completion, then
submits a second pipe read alongside a memfd write, checks
that the fast result remains available while the read is pending, cancels
the read, verifies its terminal cancellation result, and closes the queue. The writer is
closed on failure to unblock the read before cleanup.

Successful runs print one JSON object with `backend`, `pending`, `ready`,
`completion`, `elapsed_ns`, `mixed`, `cancelled`, `closed`, and `valid`. Exit status 77 indicates
that the ring is unavailable or denied. Other failures return a nonzero status.
The default and stress modes remain available.
