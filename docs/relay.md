# Local datagram relay

The [relay example](../examples/relay/main.blood) combines a native Unix datagram pair, `brt_io` batched sends and receives, `brt_events` epoll and eventfd, and a `brt_metrics` histogram. It runs entirely within one process. The default run checks four batches silently. The stress run checks 6,250 batches of 16 datagrams.

Each round disables read interest, sends a bounded batch, signals the wake descriptor, drains the wake notification, and re-enables read interest. It checks sequence numbers and drains the socket before admitting the next batch. Idle polls check for stale readiness. This models bounded admission and explicit read pausing with a single event-loop owner. It does not measure cross-thread wake latency or network throughput.

Build from the workspace with its pinned Blood compiler.

~~~sh
mkdir -p .work
blood build --release relay_demo.main -o .work/relay_demo
.work/relay_demo
.work/relay_demo --stress
~~~

The stress command emits one JSON object and exits zero on success. Fields include `sent`, `received`, `mismatch`, `dropped`, `pending`, `resumes`, `elapsed_ns`, `batch_p50_ns`, `batch_p95_ns`, and `valid`. The latency is measured from batch send start through full receipt. Percentiles are histogram estimates. The example fails immediately on unexpected socket or poll errors and checks final counts and ordering. The `dropped` field counts an observed receive timeout. Pending is the difference between sent and received on successful completion.
