# Cooperative executor

`brt_executor` provides a bounded, single-owner state-machine scheduler. It
stores task identifiers and application-defined integer values. The caller
runs each dispatched step and explicitly yields, waits, sleeps or finishes.
It does not create OS threads or run arbitrary closures. Keep one coordinator
responsible for all access to an executor.

## Scheduling

Create an executor with `Executor.new(capacity)`. Capacities range from 1 to
65,536. Spawn tasks with an optional parent, then call `dispatch` to obtain the
oldest ready task. Each dispatch must be acknowledged by exactly one of
`yield_now`, `sleep_until`, `wait` or `finish`. A task can be dispatched again
after its next wake. `dispatch` returning None means no work is ready now.

Supply monotonic nanoseconds through `advance` before processing timers.
Backwards readings are rejected. `next_deadline` returns the earliest sleeping
task's deadline, if any. Use that deadline to arm a timer or sleep in the
host event loop, then read the clock again and call `advance`. Early wakeups
are safe. `after` saturates on overflow.

`wait` suspends a task on a numeric key. `notify_one` wakes the oldest waiter
for that key. Notifications are not stored. Coordinate external event state
with the executor so that notifications cannot be lost between observing a
condition and waiting for it.

## Lifetime and cancellation

Cancelling a task cancels its descendants. Ready, sleeping and waiting tasks
become terminal immediately. A running task must acknowledge cancellation
through its next scheduling operation or `finish`. Finishing a parent also
cancels its remaining descendants. Use `is_cancelled` during long steps.

`join` returns a terminal outcome and releases the slot for reuse. Before
termination it returns None without blocking. Join each task eventually,
including cancelled tasks, to recover capacity. Handles from another executor
or from a reused slot cannot operate on the new task. A full executor rejects
new tasks. Shutdown rejects new tasks and cancels existing work. Running
steps still need to acknowledge cancellation.

The implementation scans bounded slot storage to select ready tasks and
waiters. Parent traversal is bounded by capacity. It is intended for
cooperative workloads with short steps and a single scheduling owner.
The snapshot reports cumulative outcomes and the current number of
nonterminal tasks. Terminal records remain allocated until joined.

## Example

The executor demo runs one silent round by default. With `--stress`, it reuses
the same executor for 100 rounds, scheduling four notification and timer
workers that calculate sensor batch energy and cancelling a parent/child pair
in each round. It checks FIFO
dispatch, early and backwards timer events, real clock wakeups, joins and
shutdown. Successful output is one JSON object with 600 tasks, 400 completed,
200 cancelled, 400 timer wakes and 400 notifications. A failed check exits
nonzero.

## Timed notifications

Use `wait_until(task, key, deadline)` to wait for a notification or an
absolute monotonic deadline. After dispatch, `take_wake(task)` consumes
the notification or timeout reason. An already expired deadline queues the
task immediately. Timed and untimed waiters share the same FIFO order.
Cancellation takes precedence over further work, including pending timers.

Advance the clock before delivering external notifications. A notification
delivered before the deadline wins and removes the task from timer waiting.
After advancing to the deadline, expiration wins. The scheduler cannot infer
wall-clock progress between calls to `advance`. Include `next_deadline` in
the host event loop's timer calculation.

The executor indexes deadlines with Blood's timer heap. Due slots are
sorted before dispatch to preserve slot-order wakeups. Notification,
cancellation and termination disarm the corresponding timer.
