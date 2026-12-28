# Cooperative synchronization

`brt_sync` coordinates tasks on a single `brt_executor.Executor`. Keep all
operations on the same coordinator. These primitives do not protect data
accessed concurrently by OS threads. Use a separate synchronization boundary
for cross-thread communication.

## Gates

Construct a mutex, semaphore or reader/writer gate with bounded capacity.
A running task calls `acquire` with its task token, mode and optional absolute
deadline. An available permit can be granted immediately. Otherwise the
executor parks the task and returns a request token. After dispatch, call
`claim` to consume the wake reason. Release each granted lease once.

Waiters are served in registration order. A waiting writer prevents later
readers from bypassing it. A notification reserves the permit before the
waiter runs. Call `withdraw` on abandoned or cancelled requests, including
requests whose permit was reserved, to reclaim capacity. Timed-out requests
must also be claimed or withdrawn. Slots remain occupied until cleaned up.

## Channels and selection

A bounded channel stores u64 values. `try_send` reports full or closed.
`try_recv` drains buffered values after close. `wait` parks a task for
readable or writable readiness. After dispatch, call `claim` and retry the
operation. Readiness is advisory because another task may consume the
resource first. Closing wakes both kinds of waiter.

A standalone `Select` registers up to 64 numeric source IDs per task.
`signal` wakes matching waiters in registration order, optionally all of
them. The first delivered signal wins. `claim` returns the source index,
timeout or cancellation. Signals are not retained. Call `withdraw` for
abandoned registrations. External sources must signal the same select
instance on the coordinator.

## Barrier

A barrier waits for a fixed number of arrivals. The final arrival releases
the generation in registration order. A timeout or cancelled arrival breaks
the generation when observed. Call `claim` after a wake or `withdraw` when
abandoning an arrival. Provide enough record slots for arrivals whose wakes
have not yet been claimed. Later generations can proceed while earlier
records await cleanup.

The demo runs a bounded handoff with a permit, channel, barrier and cancelled
request. Default mode is silent. Stress mode repeats the handoff 100 times
and checks 400 completed operations, 300 notifications and 100 cancellations.
