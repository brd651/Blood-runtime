# Continuous runtime checks

The [soak example](../examples/soak/main.blood) repeats a complete resource lifecycle within one process. Run the static executable from a Linux kit for a duration in seconds.

~~~sh
timeout 630 ./prebuilt/bin/soak_demo --seconds 600
~~~

Each cycle creates a queue, an anonymous file, an 8 KiB anonymous mapping and an io_uring. The program moves 1,024 values through a local multi-producer queue using a single owner, stores the expected bytes across both pages of the mapping and submits eight 128-byte writes. It allows two seconds for the drain, then checks that each request ID completed once, comparing the completion bytes and file contents to the mapping. It closes the queue before the file and releases the mapping. The [concurrent workload](queue-stress.md) checks contention separately.

A timed run needs a real ring. It accepts 1 through 86,400 seconds and finishes the current cycle before reporting. Successful JSON includes the requested duration, elapsed nanoseconds, cycles, item count, write count and before/after descriptor counts from procfs. A mismatched completion or descriptor count fails the run. A zero exit without arguments means the short two-cycle self-check passed. The short check permits the blocking fallback.

For a source build, `make qualify` runs the workload for two seconds in each build by default. `make soak` runs the full qualification with 600 seconds per build. Override the duration with `BRT_SOAK_SECONDS`. The harness limits each child to the requested time plus 30 seconds to cover cleanup. An OS or device stall can still delay an individual operation. Use an external watchdog when running the executable directly.

~~~sh
BRT_SOAK_SECONDS=3600 BRT_ROUNDS=10 make soak
~~~

This command runs the ordinary and static workloads consecutively. Read `ordinary.soak` and `static.soak` in the resulting `qualification.json`. Stable descriptor counts do not establish that all memory was released. Monitor memory use and repeat on the target kernel and hardware before choosing deployment limits.

From 1.6.0 the process also checks the descriptor count after the first cycle
and every 512 cycles thereafter. The report includes `checkpoints` and
`max_fd` for these samples. This detects drift between startup and shutdown.
Transient changes between samples can escape detection.

Use `make production` on the target hardware for one hour per build and the
[required multi-node checks](hardware.md). It rejects a host that cannot
demonstrate cross-node access and interleaved placement. The ordinary
`make qualify` records those checks as untested on a single-node machine.
Both targets run [network recovery](recovery.md) in every stress round.
