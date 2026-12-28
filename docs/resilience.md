# Failure isolation and recovery

`brt_recovery.Supervisor` owns a `brt_resources.Budget` and one circuit
breaker per group. The caller supplies monotonic timestamps and absolute
deadlines. Each attempt reserves a job, bytes and descriptors against both
the group and the global budget.

A closed circuit opens after the configured number of consecutive confirmed
failures. After cooldown, one probe may run. A successful probe closes the
circuit. Old-epoch outcomes release their original leases without changing
the current circuit. Other groups remain independent within the global budget.

Call `advance` to expire deadlines. An expired operation becomes uncertain,
opens its circuit, and retains its lease until the caller reports a terminal
outcome with `finish`. The grace period and cooldown both apply before a
new probe. An uncertain probe must also terminate before another starts.
The caller must arrange cancellation or otherwise confirm termination. An
unknown terminal outcome opens the circuit and never triggers a retry.

Only `SafeFailure` produces retry permits. The caller must establish that
repeating the operation cannot duplicate effects. Permits enforce exponential
backoff, a maximum attempt count and the original deadline. Retry permits do
not hold resources while waiting. Discard an unused permit with `discard`.
A confirmed non-retryable failure and an unknown result never produce one.

The caller can use `FaultPlan` to supply deterministic outcomes during
simulation. The supervisor does not perform I/O or invent results.
`resilience_demo.main` also drives an actual eventfd readiness notification
through `brt_loop.Driver`. The default is silent. `--stress` prints JSON
with `isolation`, `retry`, `probe`, `stale`, `grace`, `unknown`, `io`,
and `valid` flags.
