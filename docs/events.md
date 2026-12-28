# Event-driven I/O

Import `brt_events` with `allow_ffi: true` and provide `brt_events.Native, std.Unsafe`. See [the example](../examples/events/main.blood).

Create a `Poller.new(capacity)`, then add borrowed descriptor numbers with `add(fd, READ | WRITE)`. Each registration carries a slot and generation. Removing a registration invalidates earlier events and modifying or removing stale registrations fails with `Error.Stale`. Check `current` before dispatching an event that may have been queued before removal. Modify interest to zero to pause reads, then restore READ when downstream capacity returns. Poll with a reusable `Vec<Event>` and a millisecond timeout. Zero polls immediately and -1 waits indefinitely. An interrupted wait returns the OS error. Linux may report ERROR and HANGUP regardless of requested interest.

The poller borrows descriptors and does not close them. Remove each registration before closing or reusing its descriptor. The poller owns its epoll descriptor and scratch storage. Consume it with `Poller.close(move poller)`. One owner should manage registration changes and polling.

`Wake.new()` creates a nonblocking close-on-exec eventfd. Signal it to wake a poller, then drain its accumulated count. A saturated counter is already readable and signaling succeeds. For cross-thread use, keep the owner alive until all signalers have stopped, and coordinate shutdown before closing it. A shared raw descriptor may be used by a caller's native adapter during that lifetime.

`Timer.new()` creates a nonblocking monotonic timerfd. Arm with relative nanoseconds and an optional repeat interval. A zero delay disarms it. Drain returns the number of expirations since the last read. Register the timer descriptor for READ and close it after removing its registration.

The wrappers target Linux x86-64, including the packed 12-byte epoll event ABI. Borrowed descriptors must remain valid through each call. EDGE and ONESHOT require callers to drain or rearm as Linux specifies. Cancellation can be implemented by signaling a wake descriptor and checking a shared cancellation flag after polling.

Registrations also carry a unique poller identity. A registration from another poller is rejected even if its slot and generation match. Available slots are managed with a free list. Exhausted generations retire their slot permanently.

Use `signal_fd` from a scoped worker to wake the poller after setting a shared cancellation flag with release ordering. Keep the owning Wake alive until the worker has joined. The [worker test](../packages/events/tests.blood) exercises this path. A one-shot registration can be rearmed with `modify` after processing. Setting interests to zero pauses normal readiness notifications until interests are restored. Error and hangup notifications may still arrive.

The poller uses Blood's epoll constants and Linux x86-64 entry layout.
Registration ownership and one-shot rearming remain local to the poller.
Wake and timer operations live in `packages/events/wake_timer.blood`.
