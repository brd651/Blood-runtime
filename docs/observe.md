# Executor observability

The opt-in `brt_observe` package records caller-supplied events in a bounded
256-entry ring. Events carry an optional executor task token, monotonic
timestamp and amount. The token identifies a task even after its slot is
reused. Obtain live task state through the executor's inspect and list APIs.

Record dispatch and wait durations in nanoseconds. Reserve and release
amounts represent bytes. Other event amounts are application-defined. A
release exceeding live bytes or a reservation that would overflow is
rejected without changing the trace. Peak bytes and event counts cover the
whole trace lifetime, including overwritten entries. Events are returned in
oldest-first order. This object is intended for single-owner use.

Wait and dispatch latency percentiles use logarithmic histograms. A reported
percentile is the upper bound of its bucket, capped by the observed maximum.
Empty histograms and invalid percentiles return None. Regression detection
compares measurements in the same units against a baseline and an allowed
increase in basis points. A tolerance of 1000 permits an increase of 10%.
A zero baseline permits only zero.

The demo runs a real executor through dispatch, wait, notification,
completion, cancellation and failure. It checks task phases and event
accounting. Its default invocation is silent. The `--stress` invocation
runs 1000 rounds and prints one JSON object with checked counters,
latency percentiles and elapsed nanoseconds. These measurements include
clock and executor overhead and are intended for comparisons on similar hosts.
