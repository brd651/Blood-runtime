# Linux network reactor

`brt_reactor` combines `brt_events` epoll registrations with nonblocking
`brt_net` sockets and `brt_io.Handle` ownership. It supports TCP connect and
accept, exact reads, complete writes, and individual UDP datagrams. The
reactor is single-owner and handles one operation at a time. Sockets created
and accepted by `brt_net` are nonblocking and close-on-exec. Adopted sockets
must already be nonblocking.

## Deadlines and cancellation

Every operation accepts an absolute monotonic deadline in nanoseconds from
`std.perf.now_ns()`. Readiness is level-triggered, so a would-block result
rearms the wait. The registration is removed before returning, including on
timeout and cancellation. A failed removal poisons the reactor until it is
closed. Exact reads and complete writes report the number of bytes transferred
in their errors. A zero-length datagram is valid.

Borrowed handles must remain open until the operation returns. The caller
retains ownership and closes them using `brt_io.close`. To cancel from
another thread, obtain `Reactor.cancel_fd` and call `brt_reactor.cancel` with
that descriptor. Keep the reactor alive until the signalling thread finishes.
Signals coalesce and are consumed by the next operation or wait. Close the
reactor only after outstanding operations and signals have finished.

## Demonstration

The `net_demo.main` entry point performs a silent Unix socket-pair exchange by
default. Pass `--stress` to exercise TCP and UDP on IPv4 and IPv6, IPv4
multicast over loopback, socket options, timeout and cancellation. Stress
mode prints one JSON object with `tcp4`, `tcp6`, `udp4`, `udp6`,
`multicast`, `tuning`, `timeout`, `cancelled`, and `valid` booleans.
The strict stress run requires IPv6 and multicast support on the local
loopback interface. It exits nonzero when a check fails.

A timed-out or cancelled connect can still be in progress in the kernel.
Close the socket if the connection is no longer wanted. A failed exact read
or complete write may already have transferred bytes, as reported by the
error. Resume at that offset only if the application protocol permits it.
