# Scheduler

`brt_scheduler` runs a bounded batch on Blood's task worker pool. It uses scoped `fork` and `std.tasks.Task.join_ok` to launch and join
worker loops up to the smaller of the plan's worker limit and the runtime
width. The loops take local work from the tail of a deque and steal from the
head of other deques. A shared mutex protects queue operations and result
publication. Results retain input order.

Build a plan with `plan(workers, grain)` or `placed(topology, workers, grain)`.
The latter spreads placement across NUMA nodes using `brt_topology`. Discover
the topology from the current allowed CPU mask with `brt_topology.current`.
Unknown nodes are handled by the topology planner. Worker activation is
limited by the remaining queue size and grain. Workers above that limit stop
and remaining workers can steal their outstanding jobs.

Call `run(plan, inputs, pin, job)` with a synchronous function that accepts and
returns a u64. If pinning is requested and a placement is available, the
worker scopes its OS affinity to that CPU. Failure to pin falls back to the
runtime's normal placement. The job must not yield, suspend or block while
pinned. Affinity restoration is attempted after the worker loop. A plan does
not reserve CPUs or memory on a NUMA node.

The report contains the ordered values, completed and stolen counts, worker
limit and peak concurrently active loops. Steal and peak counts depend on
runtime scheduling. A batch returns after all loops finish. The task pool can
run with a single worker.

The demo checks a CPU-bound batch against a sequential calculation. Its
default mode is silent. With `--stress`, it emits JSON with 4096 submitted
and completed jobs, the observed steal count, worker limit and elapsed time.
