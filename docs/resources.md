# Resource budgets

`brt_resources.Budget` tracks one job per reservation and the declared bytes
and file descriptors for that job. Configure global and per-group `Limits`
when creating a budget. A zero limit forbids consumption of that resource.
The budget is single-owner and should be serialized by its caller.

Call `reserve(group, Cost { bytes, fds })` before starting work. Release its
lease exactly once after the resources are no longer in use. Stale and
duplicate releases return false. Leases are scoped to the budget that issued
them, and another budget rejects them even when their slots and generations
match. The implementation retains at most 65,536 reservation slots. Limits
are checked with subtraction to avoid overflow. Rejected reservations are
counted in global usage.

The pressure policy uses basis points from 1 through 10,000. Pressure becomes
high when any nonzero global limit reaches the high threshold and returns to
normal when every dimension falls below the low threshold. With
`pause_at_high` enabled, new work is denied while pressure is high. Existing
work can release resources normally.

Supply a `brt_system.Headroom` estimate with `set_headroom` to constrain
additional bytes and descriptors since that snapshot. Refresh the estimate
when external resource usage changes. Set `require_known` to reject
reservations whose required estimate is unavailable. The kernel does not reserve the estimated headroom.

Build `resources_demo.main` for a silent short check. Its `--stress` mode
performs 10,000 reservation cycles and reports JSON with the reserved,
released, rejected, stale-rejected and outstanding counts.
