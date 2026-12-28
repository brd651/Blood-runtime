# CPU topology and placement

Import `brt_topology` with filesystem capability and FFI permission for its
`brt_system` dependency. See [the example](../examples/topology/main.blood)
and [manifest](../examples/topology/package.blood).

`current()` obtains the calling thread's allowed CPU mask and discovers
Linux sysfs package, core and NUMA node IDs. Alternatively, pass an explicit
mask to `discover(mask)`. Missing or unreadable sysfs values are None.
The mask covers CPU IDs 0 through 1023. Discovery reads files and should
normally happen at startup or after topology changes.

`plan(topology, requested, policy)` returns CPU IDs in placement order.
Compact follows input order. Spread balances known NUMA nodes, then favors
unused cores. PhysicalFirst favors unused physical cores, then balances
known nodes. Unknown core or package IDs are treated as distinct CPUs.
Unknown NUMA IDs follow known nodes at equal core priority for PhysicalFirst,
and follow known nodes for Spread. Compact preserves input order. Remaining
ties preserve input order.
A request larger than the available CPU count returns a limited plan.

Use `brt_system.pin(cpu)` on the OS thread that will run the work and
restore its returned mask on that same thread. The kernel can reject a
placement if the allowed mask changes. Ensure restoration on every exit
path. A plan does not reserve CPUs or pin workers automatically. Core identity uses
physical package ID and core ID. Systems that reuse core IDs across dies in
one package can conflate distinct cores. Die IDs are currently unavailable
in the plan. Use [brt_numa](numa.md) separately to bind anonymous memory before touching its pages. Rebuild the CPU plan after a hotplug change.

Run native tests from packages/topology using `blood test --engine native`.
The example discovers the live mask, checks every planned ID and pins and
restores the current thread. It requires Linux sysfs and affinity access.

Planning maintains per-CPU counts in O(requested × CPU count) time and O(CPU count) memory. The native tests include a 1,024-CPU topology with SMT and four NUMA nodes.
