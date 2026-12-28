# Large queue stress check

The [atomic example](../examples/atomic/large.blood) supports `--large-stress` alongside the existing default and `--stress` modes. Run with at least four Blood scheduler slots.

~~~sh
mkdir -p .work
blood build --release atomic_demo.main -o .work/atomic_demo
BLOOD_THREADS=4 .work/atomic_demo --large-stress
~~~

The example creates a 1,024-slot MultiQueue, checks prefill, full, FIFO and empty behavior, then shares it across two producers and two consumers. Producers generate disjoint ranges totaling 120,000 IDs. Consumers increment one atomic counter per ID. After joining, the example checks every counter is exactly one and the queue is empty, then releases the queue. Workers check a shared stop flag and a 15-second deadline.

The command emits JSON with `suite`, `passed`, `workers`, `capacity`, `expected`, `received` and `elapsed_ns`. Exit status zero requires successful validation. Fewer than four scheduler slots or an unavailable queue capacity fails the check. Timing includes setup and validation and is unsuitable as a throughput benchmark.
