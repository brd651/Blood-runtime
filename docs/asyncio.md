# Asynchronous I/O

`brt_asyncio` provides a bounded, single-owner Linux x86-64 queue. It submits
positioned reads and writes through io_uring when available. The optional
blocking backend uses pread64 and pwrite64 and returns results through the
same polling interface. Blocking submission can block the calling thread.

## Use

See [the self-checking example](../examples/asyncio/main.blood) and its
[manifest](../examples/asyncio/package.blood). Provide `brt_asyncio.Linux` and
`std.Unsafe` at the application boundary and grant the dependency FFI access.

- `Queue.open(depth, fallback)` accepts 1–256 slots. With fallback
  disabled, setup errors are returned. Inspect `backend()` to identify the
  selected backend. `Queue.blocking(depth)` explicitly selects blocking I/O.
- `write(fd, offset, bytes)` copies the supplied bytes. `read(fd, offset, size)`
  allocates a destination. Both return a unique request ID. Keep the descriptor
  open and do not reuse its number until the original completion arrives.
  The caller owns the descriptor throughout.
- `poll(false)` checks for a completion. `poll(true)` waits when necessary.
  Each completion contains its ID, signed result and owned data. A negative
  result is a Linux errno. A positive result can be shorter than requested.
  Data contains the completed bytes for either operation.
- `cancel(id)` requests kernel cancellation where supported. False means no
  control was queued. True means a cancellation was requested. The original
  completion remains authoritative, and may report success even after a
  cancellation request. The blocking backend cannot cancel completed writes.
- `close(move queue)` drains original and cancellation completions before
  releasing storage. It may wait indefinitely for a stuck operation. Keep
  descriptors open until close returns. On unexpected ring errors the queue
  retains uncertain allocations to avoid freeing memory still in use.

The queue is intended for one owning thread. Use positioned operations on files and [send and receive](ringnet.md) on sockets. Each ordinary submission copies its input and each
completion copies returned bytes. Each request is limited to 1 MiB. Memory use depends on the sizes of requests
and outstanding completions. Bound application request sizes as well as depth.

See [failure handling](async-faults.md) for mapping cleanup, submission rollback and the lifetime of buffers after a drain error.

## Validation

Run the native tests in `packages/asyncio`. The example performs two positioned
writes and a read against an anonymous file. Run `asyncio_demo --ring` to
require a real ring. Exit 0 means the real ring completed the exercise, 77 means
the kernel or sandbox denied or lacks the facility, and other statuses indicate
failure. A successful default run can use the blocking fallback.

The implementation uses Linux ring layouts and sequentially consistent fences
around naturally aligned 32-bit shared indices, with no SQPOLL mode. This
relies on x86-64 single-copy aligned loads and stores. Clang 21 output
contains 32-bit mov instructions and lock-or/mfence ordering instructions.
The static link audit checks the generated poll and submission paths for
these instruction patterns. The compiler emits ordinary pointer accesses
plus fences. The public Blood API currently lacks a raw-address atomic u32
operation for these kernel mappings. Review the generated code before
changing compilers or architectures. The strict stress run passed on a host
permitting io_uring. Cancellation races and error recovery still need sustained workload qualification.

Run `asyncio_demo --stress` for 32 rounds of 32 outstanding writes, ID-based
completion matching, copied-buffer lifetime checks, cancellation races, partial
reads, EOF and a bad descriptor. Use `--ring --stress` or `--ring-strict --stress`
to require the real kernel backend. Exit 77 indicates unavailable io_uring.

The strict stress command prints one JSON object on success or validation
failure. Fields are `backend`, `cancel_attempted`, `cancel_submitted`,
`cancelled`, `late_writes`, `duplicate_rejected`, `unknown_rejected`, `closed` and
`valid`. Strict mode requires every first cancellation request to be submitted.
Each submitted request is accounted for by either a cancelled original
completion or a successful late write. The kernel may choose either outcome.
The strict command exits 77 if io_uring is unavailable, before printing JSON.

## Deadline-aware draining

Call `queue.drain_until(deadline)` with an absolute `std.perf.now_ns()`
deadline. The call uses nonblocking ring entry and bounded poll waits.
`Drain.Ready` means the kernel has no outstanding original operations or
cancellation controls. Completed results remain in the queue for `poll` to
collect. `Drain.Pending { remaining }` counts outstanding original operations
and cancellation controls. The queue and its buffers remain owned by the caller
on timeout or error. Retry with a later deadline or collect completions with
`poll`. An expired deadline still permits reaping already available results.

Cancellation is best effort. Request it with `cancel(id)` before draining
when appropriate. A cancellation can race with successful completion.
Keep descriptors open through completion. After draining, collect results
before `close` if their contents are needed. The original blocking close
continues to drain and discard results.

Stop submitting new work before calling `drain_until` during shutdown. A ready result can still have `pending() > 0` because the application has yet to collect those results. An expired wait cannot interrupt a blocking submission or a system call already in progress. The [pipe example](drain-demo.md) demonstrates recovery without closing a live descriptor.

## Registered I/O

Use [FixedQueue](fixed.md) for registered file descriptors, buffer pooling and resubmission of completed buffers. It requires io_uring.

## Socket I/O

[Net](ringnet.md) keeps a registered datagram socket and recycles provided buffers across multishot receives. It uses a separate ring.

## Standard library boundary

The standard poll timeout conversion handles rounding and saturation. Drain loops retain their 10 ms maximum wait. The native ring remains responsible for registered files and buffers, positioned file operations, multishot accept and terminal-completion ownership. Standard socket Uring has a different operation and ownership contract.
