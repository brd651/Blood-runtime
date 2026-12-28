# Metrics and workload profiling

`brt_metrics.Histogram` records unsigned samples in 64 logarithmic buckets without allocation. Bucket 0 covers 0–1 and bucket n covers 2^n through 2^(n+1)-1. Percentiles use nearest rank and return the bucket upper bound, capped at the largest sample. They are estimates. An empty histogram or a percentile outside 1–100 returns None. Counts and sums saturate. Merge combines independent histograms. Each mutable histogram needs a single owner or external synchronization.

`per_second(count, elapsed_ns)` returns None for zero duration. Values use a floating-point conversion and are intended for reporting.

## Repeat the comparison

Build the [profile example](../examples/profile/main.blood) in the runtime workspace with its pinned Blood compiler.

~~~sh
blood build --release profile_demo.main -o .work/profile_demo
.work/profile_demo
.work/profile_demo --bench
~~~

Create .work first if needed. The default run checks both paths quietly. The benchmark prints JSON with operation count, checksum, total elapsed nanoseconds for each path, and approximate reuse percentiles over five trials. Each trial processes 200,000 values. The paths alternate order to reduce order bias. One allocates a 256-byte buffer for every value and the other reuses one buffer. Both check identical checksums.

The benchmark is a microbenchmark. Compiler optimization may eliminate work, especially in the reuse path. Results do not establish application throughput or latency. Use representative workloads and inspect generated code before drawing performance conclusions. Lost counts are zero for this synchronous example.

Run `blood test --engine native` from `packages/metrics` for histogram boundaries, merging, saturation and rate tests.

## Sustained queue pressure

Run `BLOOD_THREADS=4 .work/profile_demo --stress` with at least two scheduler slots. The example runs a producer and consumer against a bounded 32-entry queue for 100,000 messages. The producer retries on full, the consumer checks sequence order and exercises a four-slot buffer pool, returning every lease. A 30-second deadline bounds the run. The queue closes after the producer stops and the consumer drains it.

The command emits one JSON object with `sent`, `received`, `retries`, `errors`, `checksum`, `elapsed_ns`, `live_leases`, `queued` and `valid`. Success requires matching counts, the expected arithmetic checksum, zero errors, zero live leases, an empty closed queue, and exit status zero. Retry count and timing depend on scheduling. A single run exercises repeated queue wraps and backpressure without simulating a production workload.

`--bench` emits `operations`, `checksum`, `baseline_ns`, `reuse_ns`, `reuse_p50_ns`, `reuse_p95_ns`, `samples` and `lost`. Times include the clock overhead around each whole trial. Percentiles are approximate upper bucket bounds capped at the largest observed duration. The benchmark checks both paths against the expected checksum. Compiler optimizations can remove substantial work, so timings are illustrative and do not establish a general speedup.

The histogram uses standard leading-zero and saturating arithmetic operations. Its integer bucket bounds remain available for local latency summaries.
