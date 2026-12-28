# Worker planning and execution

Import the local package in packages/workers as brt_workers. The package declares the Scheduler capability and requires no native permission. Supply std.tasks.PoolTasks at the application boundary. The worker package was checked with Blood 0.0.22, 0.0.24 and 0.0.25.

## Planning

capacity() reads the active task provider's runnable width and carrier limit. It leaves allowed_cpus unknown. Supply a separately measured CPU count in Capacity when a placement policy requires one. plan(c, requested, reserve, endpoints, fixed) returns workers **per endpoint** and a Reason. The total budget is the minimum of runnable width, carrier count and the known CPU count. The reserve is subtracted once, then the remainder is divided among endpoints. Unknown CPU count leaves the task limits in force. Zero endpoints is invalid. Fixed ownership returns zero when all requested workers cannot fit. A degradable batch can return fewer workers.

For two endpoints with 64 workers each and four reserved slots, the required budget is 132. With a budget of 64, a degradable plan returns 30 per endpoint and a fixed plan refuses. This planner uses a conservative CPU bound for CPU-oriented work. Blocking workloads may choose a different policy using the reported carrier limit and explicit reserves. The capacity snapshot cannot guarantee successful thread creation.

group(items, workers, slot) partitions indices into strided disjoint groups. Check the returned Option before using the group. Iterate first, first + stride and so on while below end, guarding against overflow for untrusted large inputs.

## Execution

ordered(items, workers, job) runs a bounded batch and returns results in input order. checked_run executes boolean jobs and reports success and failure counts. Zero workers returns None. Both join their started work before returning.

unordered(items, workers, job) invokes the caller's side-effecting callback as jobs finish and returns after the workers join. Publish inside the callback using a shared atomic or a channel. It returns false for zero workers. Completion order is unspecified. Cancellation may leave some jobs unstarted under the underlying task provider.

counter(), publish(counter, value), and read(counter) provide a padded release/acquire counter for owned memory. Use one writer per counter. stop_flag(), stop(flag), and stopping(flag) provide a cooperative stop signal. For cross-worker sharing use Blood's scoped atomic captures as shown in run_tests.blood. The structs contain noncopy atomic values and obey Blood's ownership rules.

Stop intake, signal workers, unblock any blocked channel senders or receivers, join workers, read final counters and release resources in that order. The stop flag alone cannot interrupt an arbitrary blocking syscall. Use the caller's timeout or cancellation-aware I/O. The package does not forcibly terminate threads or restart failed jobs.

## Verification

Run blood test --engine native from packages/workers. Tests cover bounded ordering, failure counts, sparse budgets, fixed ownership, partition coverage, publication, cooperative stop and join. The unordered callback is a publication point and can use application-owned error handling.

collect(channel, count) receives results in publication order and returns early on channel closure. Run producers concurrently when using a bounded channel. Close the channel after producers finish, or close it to unblock senders on failure. Include the job index in each message when correlation is needed. This lets the application publish each result immediately without waiting for earlier jobs.

For large index ranges, use advance(group, current) to obtain the next index safely. It returns None at the end or for an invalid stride. Planning subtracts reservations and divides the remaining capacity, avoiding multiplication of endpoint counts. The bounded producer test exercises a one-message channel, concurrent publication and early closure after three of five requested messages.
