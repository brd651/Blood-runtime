# Running a service

The [batch example](../examples/service/main.blood) handles finite jobs. The [recorder example](../examples/recorder/main.blood) shows an explicit coordinator, a queue and reusable buffers. Both use the same job accounting.

## Decide how much can run

1. Read `brt_workers.capacity()`. Use an explicit reserve for coordinators that must run independently. Set `allowed_cpus` to the measured mask count when that limit applies. Call `plan(capacity, requested, reserve, endpoints, fixed)`. The result is per endpoint. Handle a zero-worker result before starting the application.
2. Check `brt_system.headroom(limits, reserve_fds, reserve_bytes)` if the application uses those resources. Decide how to handle missing or changing measurements. A reading cannot reserve capacity on the machine.
3. Construct `blood_runtime_ext.Config`. Assign a unique `run_id` per live or potentially delayed ticket stream. Pass positive `requested`, `workers`, `max_jobs` and `max_bytes`, with workers no greater than requested. Set `grace_ns` to the drain window. Set `retries` to the maximum number of extra attempts per eligible job. It defaults to zero.

The service charges declared active bytes. Include queued and in-flight payloads in each charge. Code, metadata, thread stacks, temporary workspaces and other allocations still consume memory. Use the buffer pool for a separate physical payload limit.

## Finite work

Call `run_batch(config, reason, costs, options, token, job)`. The result is `None` for invalid configuration. Each wave fits the worker, job and payload limits. Results are joined before starting the next wave. Oversize entries are rejected. Cancellation or an expired deadline ends dispatch and records the number of inputs never considered. In-flight callbacks run to completion. Use cancellation-aware operations for work that could otherwise block indefinitely.

The callback receives a zero-based input index and a one-based attempt. Return `Done`, `Failed`, `Cancelled` or `Unknown` to finish. Return `TryAgain` only for a confirmed failure. The runtime retries only when the caller also set `safe_to_repeat`, the retry budget permits it and dispatch is still open. An unknown result is terminal. The runtime cannot determine whether a remote peer committed a write.

## Continuous intake

One coordinator owns the mutable `Service`. Workers can return their copyable tickets and outcomes through a channel. The coordinator makes these calls.

| Call | Effect |
| --- | --- |
| `start(config, reason)` | Create a running service and retain the explanation for its worker count. |
| `admit(bytes, safe_to_repeat)` | Reserve one job and its byte charge. Return a ticket or a typed refusal for closure, size, capacity or ID exhaustion. |
| `retry(ticket)` | Rotate the serial on a live, eligible ticket. The old ticket becomes stale. |
| `finish(ticket, outcome)` | Accept one final result, release its charge and reject duplicates or foreign tickets. |
| `observe_queue(items, bytes, total_dropped)` | Record a queue snapshot for this service. Report cumulative drops across all contributing queues. |
| `stop(now_ns)` | Close admission and begin draining. Repeated calls preserve the first deadline. |
| `tick(now_ns)` | Move to cancelling after the grace period if work is still active. |
| `poll_shutdown(now_ns, source)` | Advance the same state and signal a shared cancellation source when due. |
| `snapshot()` and `report()` | Read counters or a complete JSON-encodable report at any phase. |

Close the real producer queues when intake stops. Drain accepted entries and account for displaced payloads. Wake waits with queue closure, cancellation or I/O deadlines. Join started workers, process their final acknowledgments, then release leases and descriptors. The coordinator reaches `Stopped` only after all tickets finish. A timed-out operation retains its charge until the worker returns or the caller reports a final outcome. Cancellation is cooperative. No thread or outstanding pointer is forcibly reclaimed.

A valid report satisfies `accepted = completed + failed + cancelled + unknown + active`. Retries do not increase accepted jobs. Drops describe queue policy and can overlap a cancelled job. Update queue statistics after each material change. The runtime clamps the last sample to current live work between observations. Publish a fresh snapshot before reading exact queue depth.

## Time

`after(now_ns, delay_ns)` saturates on overflow. `timeout(delay_ns)` samples the provided monotonic clock. `remaining` and `poll_ms` compute a remaining duration and an upward-rounded bounded poll timeout. `wait_until` requires a progressing clock and a cancellation token. `interval(start_ns, period_ns)` coalesces missed periods and preserves the original phase. It returns no further ticks when the next timestamp would overflow.

Use explicit timestamps or `std.sys.Clock.Test.advance` for deterministic state transitions. For file descriptor polling, use the clock and zero-deadline convention in the [I/O guide](io.md). Avoid mixing clock origins.
