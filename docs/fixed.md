# Registered buffers and files

`brt_asyncio.FixedQueue` owns a dedicated Linux x86-64 io_uring ring.
It registers a stable pool of up to 256 buffers, with a maximum buffer
size of 1 MiB and a total allocation limit of 64 MiB. Registration requires
kernel support and sufficient locked-memory allowance. Open fails explicitly
when registration is denied or unavailable. The ordinary Queue remains
available for applications that want a blocking fallback.

Open with a list of file descriptors to register. `FixedFile.Registered`
addresses that list by zero-based index. The kernel holds references to
registered files after open succeeds, so the original descriptors may be
closed. `FixedFile.Descriptor` uses an ordinary descriptor, which must remain
open until completion.

Reserve a buffer, optionally fill it, then submit a positioned read or write.
Submission uses READ_FIXED or WRITE_FIXED. A buffer cannot be submitted twice
or recycled while in flight. Poll delivers completion metadata and retains
the buffer. A completed buffer may be submitted again without copying its
payload, including after a short operation or an OS error. Check the signed
result before deciding the next operation. `copy_result` optionally copies
bytes into caller storage. Recycle when finished. Recycled handles are stale
and rejected. Handles belong to their originating queue and must never be
used after its close.

`drain_until` takes an absolute monotonic nanosecond deadline. It returns
false on timeout, preserving ownership and all results for later polling.
It returns true when no operations remain in the kernel. Poll still delivers
retained completions. `close` blocks while draining. On an unrecoverable ring
failure it retains the backing allocation because the kernel may still
reference it. Applications needing bounded shutdown should
drain before closing.

The fixed_demo example is silent by default. Its `--stress` mode requires a
real ring, exercises ordinary and registered descriptors, closes the original
registered descriptor, and forwards read data to a write using the same
registered buffer without a payload copy. It emits JSON on success. Exit 77
indicates unavailable or denied ring support.

The pool tracks the initialized prefix of each buffer. A read replaces that
prefix with the actual number of bytes read, or zero on error. A write cannot
exceed that prefix. This prevents forwarding old bytes after a short read.
Each queue has a random 128-bit owner cookie, so stale handles from a closed
queue cannot practically alias a newly allocated queue at the same address.

`cancel` submits a best-effort cancellation for an in-flight buffer. A true
return indicates the control was submitted. The original completion must still
be collected, and may report success if it won the race. Cancellation controls
have separate accounting and each submission has a unique request ID, so a
late cancellation cannot affect a subsequent use of the same buffer.
