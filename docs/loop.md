# A cooperative Linux event loop

`brt_loop.Driver` runs one coordinator with up to 65,534 tasks. It combines
[executor tasks](executor.md), [epoll](events.md), monotonic timers, an
eventfd for stop requests and [io_uring](asyncio.md) completion readiness.
Each independent driver has a single owner.

1. Create a driver with `Driver.new(capacity)`. Use `spawn(value,parent)` to
   associate a task with an integer such as a connection index.
2. Call `next(until)` with an absolute `std.perf.now_ns()` deadline. Zero
   performs one poll. Pending I/O is checked even when a task keeps yielding.
3. For each step run bounded work, then call `watch`, `watch_ring`,
   `sleep_until`, `yield_now` or `finish`. Check the return value. On a
   registration failure the caller still owns the running step. A watch
   accepts READ, WRITE or both. Keep a single registered task per descriptor.
4. Check `timed_out` before using the returned readiness flags. Timeout takes
   precedence over readiness observed after the deadline. Read or write
   nonblocking and rearm if the operation would block. A ring owner should
   collect completions with `poll(false)` and route them by request ID.
5. Join terminal tasks to release slots. Cancelling a parent removes its
   descendants' pending interests. A running task must still acknowledge
   cancellation. A thread can request shutdown by calling
   `brt_events.signal_fd` on the borrowed `stop_fd()` while the driver lives.
   Stop all signalers before consuming the driver with `Driver.close`.

Descriptors and rings remain caller owned. Keep them alive until a watch
ends or the driver is destroyed. Driver cancellation only cancels the wait.
Drain or cancel the underlying kernel operation separately. On an epoll
removal failure close the driver before releasing borrowed descriptors.

The [example](../examples/loop/main.blood) exercises stream readiness and
timeouts. With `--stress` one driver completes 1,024 eventfd waits, one
io_uring file write and one timer. This measures multiplexing. It does not
measure TCP throughput. Allow at least 1,032 descriptors and a real ring.

The driver uses `std.sys.poll_timeout_ms` to convert absolute deadlines
to relative poll timeouts and rechecks the clock after waking.
