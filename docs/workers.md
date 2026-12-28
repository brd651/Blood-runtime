# Worker planning and execution

Import the local package in packages/workers as brt_workers. The package declares the Scheduler capability and requires no native permission. Supply std.tasks.PoolTasks at the application boundary.

## Planning

capacity() reads the active task provider's runnable width and carrier limit. It leaves allowed_cpus unknown. Supply a separately measured CPU count in Capacity when a placement policy requires one. plan(c, requested, reserve, endpoints, fixed) returns workers **per endpoint** and a Reason. The total budget is the minimum of runnable width, carrier count and the known CPU count. The reserve is subtracted once, then the remainder is divided among endpoints. Unknown CPU count leaves the task limits in force. Zero endpoints is invalid. Fixed ownership returns zero when all requested workers cannot fit. A degradable batch can return fewer workers.

For two endpoints with 64 workers each and four reserved slots, the required budget is 132. With a budget of 64, a degradable plan returns 30 per endpoint and a fixed plan refuses. This planner uses a conservative CPU bound for CPU-oriented work. Blocking workloads may choose a different policy using the reported carrier limit and explicit reserves. The capacity snapshot cannot guarantee successful thread creation.

group(items, workers, slot) partitions indices into strided disjoint groups. Check the returned Option before using the group. Iterate first, first + stride and so on while below end, guarding against overflow for untrusted large inputs.

## Execution

Use std.tasks.for_n_bounded for ordered results and std.tasks.for_n_unordered for callbacks. Both require a positive worker count. checked_run reports boolean job counts and returns None for zero workers.

Use std.sync.Atomic and CachePadded for publication and cooperative stop flags. A stop flag cannot interrupt an arbitrary blocking syscall. Unblock senders and receivers before joining workers.

Run the native tests for planning and partition coverage. Use a bounded channel for publication-order collection. Receive until the requested count or channel closure, and close the channel to unblock senders on failure. Include the job index in each message when correlation is needed.

Use advance(group, current) for the next index without overflowing. It returns None at the end or for an invalid stride. Planning subtracts reservations and divides the remaining capacity to avoid multiplying endpoint counts.

Stop intake, signal workers, unblock channel senders and receivers, join workers and release resources in that order. Use cancellation-aware I/O for blocking operations.
