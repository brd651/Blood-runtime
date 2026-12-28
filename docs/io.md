# brt_io 2.0.0

Linux x86-64 descriptor and IPC helpers. The package uses native calls through a local FFI boundary. Use a local path dependency with native access. Provide Native and std.Unsafe for native operations. Provide std.os.Libc for standard descriptor operations and close. Review the package before granting native access.

## Operations

- Handle owns a std.os.Fd. adopt takes ownership of an existing unowned descriptor. raw borrows its number and fd borrows the standard owner. Keep that owner alive while using the view. close consumes the handle even when close reports an error. Never close the borrowed number separately.
- memory_file creates a close-on-exec anonymous file. resize sets its length. pipe and socket_pair create close-on-exec descriptors. Close both handles on every exit path.
- read_some and write_some report actual progress. read_exact and write_all loop until complete or failure. Positioned read_at, write_at, read_exact_at and write_all_at leave the file cursor unchanged. End indicates premature EOF or zero write progress. Positioned writes use std.os.Fd.pwrite, which rejects O_APPEND descriptors with EINVAL. Standard descriptor calls retry interrupted operations and expose errno through Error.Os.
- send_file_some performs one positioned sendfile operation. transfer_step falls back to a positioned read and write for unsupported operations. Advance the source offset by the returned count. copy_at copies between positioned file ranges and returns the count copied, including on EOF.
- send_handle sends a one-byte marker and one descriptor over a Unix stream. The sender retains ownership. receive_handle returns a new close-on-exec descriptor. Both peers must agree on framing and avoid other reads competing for the marker. Truncated and multiple-descriptor messages are rejected and delivered extras closed.
- wait_ready accepts Linux poll event bits and an absolute std.perf.now_ns deadline. Zero means unlimited. A true atomic cancellation flag stops the wait. Returned bits include error and hangup events, which callers must inspect.

## Batch datagrams

Use `MessageBatch` for connected datagram sockets or UDP with separate IPv4 or IPv6 destinations. The [complete example](../examples/mmsg/main.blood) shows how to transfer ownership from a Blood socket and reuse received addresses for replies. The [manifest](../examples/mmsg/package.blood) grants the required FFI access.

~~~blood
let tx = brt_io.MessageBatch.new(32, 1500)?
let rx = brt_io.MessageBatch.new(32, 1500)?
tx.push(b"first", .None)?
tx.push(b"second", .None)?
let sent = brt_io.sendmmsg(sender, mut tx, 0, brt_io.MSG_DONTWAIT)?
let count = brt_io.recvmmsg(receiver, mut rx, brt_io.MSG_DONTWAIT | brt_io.MSG_TRUNC)?
~~~

Here `sender` and `receiver` are connected handles, such as the two returned by `brt_io.datagram_pair()`. Close both with `brt_io.close` when done. Provide `brt_io.Native` and `std.Unsafe` around the calls. The example above shows one attempt. A service should track progress and wait for readiness if necessary.

- **Storage.** Allocate 1–1,024 slots with a payload capacity of 1–65,535 bytes each. The batch reserves payloads, headers, one I/O vector and one address per slot, plus result metadata. `push` copies the payload into the next slot. Empty datagrams are valid. A full batch or oversized payload returns `Error.Invalid`. Reuse the allocation with `clear()`. Clearing does not scrub memory.
- **Sending.** Use `.None` for a connected peer or `.Some(address)` for a per-message destination. `sendmmsg(socket, mut batch, first, flags)` submits the entries from `first` to the end. Pass 0 or `MSG_DONTWAIT` for flags. The wrapper adds `MSG_NOSIGNAL`. Advance `first` by the returned **message count**. If the kernel accepted a prefix, keep the unsent suffix for a later attempt. An empty suffix returns zero.
- **Receiving.** `recvmmsg(socket, mut batch, flags)` replaces the readable entries. On blocking sockets, flags 0 can wait for all slots. `MSG_WAITFORONE` waits for the first datagram and collects any others already available. `MSG_DONTWAIT` tries immediately. When no messages are available, the latter returns `Error.Os { code: 11 }` (EAGAIN) and the batch is empty.
- **Results.** Use `info(i)?` and `payload(i)?` only in `0..batch.len()`. The peer is optional. The payload borrows the slot and cannot extend beyond its capacity. With `MSG_TRUNC` requested, `info(i)?.len` can report the original datagram length even if the payload was truncated. Check `info(i)?.flags & brt_io.MSG_TRUNC` before processing. The wrapper rejects resending a truncated datagram.
- **Deadlines.** `recvmmsg_until(socket, mut batch, deadline, cancelled)` uses `wait_ready` and a nonblocking drain with `MSG_TRUNC`. The deadline is absolute `std.perf.now_ns()` time, or zero for no deadline. A competing reader can consume readiness, so the helper repeats the wait after EAGAIN. It returns `Error.Timeout` or `Error.Cancelled` with an empty batch.
- **Scope.** The typed API covers synchronous datagrams. Use Segments for scatter/gather on connected datagrams and receive_metadata for supported ancillary metadata. Raw host exports can support other kernel flags. The ordinary build resolves the Linux ABI through its normal system provider. The static build uses the native Blood host. Neither path emulates batching with a loop of single-message calls.

Run the mmsg example for offline checks. Optional UDP checks use local ephemeral ports.

~~~sh
./prebuilt/bin/mmsg_demo --udp4
./prebuilt/bin/mmsg_demo --udp6
~~~

## Operating limits

Basic transfers block on blocking descriptors. Poll readiness can change before the next transfer. Use the deadline-aware helpers on nonblocking descriptors to retain partial progress and respond to cancellation. The polling cancellation interval is at most 50 ms, subject to scheduling. Callers must arrange SIGPIPE handling before native writes on a closed pipe or socket. Standard Linux sendfile blocks SIGPIPE on the calling thread and drains any signal it generated before restoring the mask. The basic read_exact and write_all helpers discard partial counts on error. Use the single-step functions when progress must survive errors. Raw descriptor operations require the caller to keep handles live throughout the call.

IPC is a Linux x86-64 ABI implementation with 64-bit msghdr and cmsghdr fields. It supports one descriptor and one marker per message. Higher-level message framing belongs to the application. The allocation used to construct syscall records is released on each path.

## Verification

Run `blood test brt_io --engine native` from the workspace root. Batch tests include a 1,024-slot ordered drain, partial sends, empty datagrams, truncation, reuse, error paths, cancellation and deadlines. Other tests cover anonymous files, positioned transfers, EOF, pipes, Unix descriptor passing, rejection and cleanup of duplicate descriptors, cancellation, deadlines, readiness, partial progress and guarded broken-pipe handling. The [IPC example](../examples/ipc/) runs in both ordinary and static builds.

For a workspace dependency, include both packages as workspace members and grant allow_ffi on the dependency. The application declares ffi: Ffi {} and provides brt_io.Native and std.Unsafe for native operations. See examples/ipc for the complete example.

For writes to pipes and sockets, write_all_guarded and transfer_step_guarded acquire Blood's scoped SIGPIPE guard and restore it on exit. They require std.sys.Process. For a hot loop, acquire one guard around multiple unguarded operations and restore it after the loop. The guard changes process-wide SIGPIPE behavior while held. Test live device behavior and workload performance separately.

## Deadline-aware exact transfers

Use nonblocking_pipe for a nonblocking pipe, or supply an already-nonblocking socket or pipe. read_exact_until and write_all_until return a Transfer with bytes completed and a status of Complete, End or Failed with a typed Error. Failed preserves timeout, cancellation and operating-system errors alongside the byte count. Resume from that count only when appropriate for the application protocol.

Deadlines use the same absolute monotonic time as wait_ready. Zero disables the deadline. Cancellation is checked while waiting, with a polling interval of up to 50 ms plus scheduling delay. Empty transfers complete immediately. A write holds the scoped SIGPIPE guard for the whole operation. The caller must ensure the descriptor is nonblocking for the entire operation, including when other threads share its open file description. Readiness can change before the next syscall. An EAGAIN result triggers another wait.

## Scatter/gather and UDP offload

`Segments.new(slots, width)` allocates fixed storage. Append segments with
`push`, then call `send_segments(socket, mut segments)` on a connected datagram
socket. The kernel receives one datagram assembled from the vectors.
`receive_segments(socket, mut segments)` receives nonblocking into fixed
width slots and returns copied bytes and message flags. Inspect MSG_TRUNC
before processing. Read the resulting slots with `part(i)`.

`udp_segment_size(socket, size)` sets Linux UDP_SEGMENT and
`udp_gro(socket, enabled)` sets UDP_GRO. Errors preserve Linux errno.
Applications may fall back to ordinary datagrams when the kernel or device
does not support offload. A size of zero disables segmentation.

`parse_ancillary(bytes, flags)` validates Linux x86-64 control messages
for UDP_GRO segment size and SCM_TIMESTAMPNS realtime nanoseconds. Rejects
control truncation, malformed lengths, invalid timestamps and duplicate
recognized records. Enable timestamp delivery with
`timestamp_ns(socket, true)`. Call `receive_metadata(socket, mut buffer)` for
the copied length, Linux flags and optional timestamp and GRO segment size.
It uses nonblocking I/O. A timestamp is measured against the realtime clock.
A coalesced payload may have a shorter final segment. Check MSG_TRUNC before
splitting it. A truncated control record returns `Error.Protocol`.

Run `offload_demo` with no arguments for a local scatter/gather check. The
optional `--udp4` and `--udp6` checks enable GSO, GRO and timestamps on
loopback, verify the payload and require a kernel timestamp. They accept
separate datagrams when Linux chooses to deliver the segments individually.

### Unexpected descriptor control messages

`receive_metadata` requests close-on-exec for received descriptors and
closes any SCM_RIGHTS or SCM_PIDFD descriptors delivered with the datagram
before parsing timestamps or GRO metadata. Truncated control data returns
`Error.Protocol`. Use `receive_handle` for explicit descriptor transfer.
