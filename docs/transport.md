# Transport

`brt_transport` provides caller-driven Linux x86-64 socket transport primitives. It does not start background threads.

`Relay` moves stream bytes through a nonblocking kernel pipe using splice. Both sockets must remain open and nonblocking. Call `step` when either endpoint is ready, accounting for its received, sent and pending counts. A finished relay has observed EOF and drained the pipe. Closing early discards pending bytes. Arrange SIGPIPE handling before calling `step`. Linux splice has no per-call suppression flag. For a batch of calls use the [scoped process guard](io.md) if compatible with the other threads in your application. The configured limit bounds pending bytes.

`Pool` owns close-on-exec duplicates of inserted descriptors. Check out a ticket, obtain its borrowed descriptor with `fd`, and release the ticket before removal. Tickets become stale after release and are rejected by other pools. `BufferPool` similarly provides bounded reusable receive scratch slots with explicit lease release and checked copies. Its leases are also scoped to the issuing pool.

`Pacer` is a byte token bucket using caller-supplied monotonic nanoseconds. Rate and burst are bounded to one billion. TCP user timeout, not-sent low-water and busy-poll socket options report kernel errors.

`brt_asyncio.Acceptor` owns a dedicated strict io_uring multishot accept ring. Keep the listener open through close. Each returned Accepted owns a nonblocking close-on-exec descriptor. Cancel requests do not establish completion. Close cancels the request and drains unclaimed accepted descriptors. Treat a failed close as a shutdown error. If the kernel cannot complete cancellation, the final cleanup can reclaim only descriptors visible in the completion queue. Kernel support and permission are required for multishot accept.

Run `transport_demo.main` for the silent local splice and buffer self-check. Run with `--stress` for 1,000 verified relay rounds and eight local loopback clients on one multishot accept and an explicit cancellation drain. Stress requires io_uring access and emits JSON on success. The counts describe application operations and payload bytes.

The byte pacer adapts the official ratelimit bucket to partial grants and clamps backward timestamps. Socket relay and lease ownership remain local.
