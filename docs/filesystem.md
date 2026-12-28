# Asynchronous filesystem

`brt_filesystem` uses a dedicated Linux io_uring with page-aligned staging
storage. Open files with `File.open` or create an unnamed file with
`File.temporary`. Submit reads, writes and flushes through a
`Filesystem`, then retrieve completions with `poll`. A successful
submission duplicates the file descriptor, so closing the original does not
invalidate the request. Tokens identify the originating queue. Provide `std.os.Libc` for `File.close` and `brt_asyncio.Linux` with `std.Unsafe` for queue operations.

Direct files require 4096-byte aligned offsets and lengths. The kernel or
filesystem may impose additional constraints. Use a filesystem that supports
`O_DIRECT` and `O_TMPFILE` for the stress demonstration. The queue copies
write payloads into aligned storage and returns read data in the completion.
Short operations and negative kernel error codes are reported in
`FileCompletion.result`. Await writes before submitting a flush when ordering
matters. `drain_until` uses an absolute monotonic deadline and retains results
for polling. Close joins outstanding work and may block. If a kernel error
prevents draining the ring, close releases all duplicated file descriptors
and retains the staging mapping until exit to protect pending kernel access.

The default `filesystem_demo.main` performs a silent anonymous-file smoke
check. `--stress` exercises buffered and direct io_uring writes, reads,
full and data-only flushes, and alignment rejection. It prints JSON containing
`buffered`, `direct`, `flush`, `rejected`, `completed`, and `valid`.
