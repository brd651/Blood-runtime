# Linux hardware validation

The opt-in `hardware_demo` example exercises native Blood NUMA mappings and
CPU affinity on Linux x86-64. It reads the effective memory-node list from
`/proc/self/status` and discovers allowed CPUs and their nodes through the
runtime topology package. Node IDs must fit the runtime's 64-bit mask.

The default invocation is silent. Pass `--bench` for a JSON report.
Read `status`, `cross_node` and `interleave` to see which trials succeeded. Pass
`--require-multi` to require successful cross-node and interleaved placement.
A single-node host can complete its available checks, while the multi-node
checks remain `untested`. The multi-node gate exits unsuccessfully in that
case. Kernel or container policy can deny NUMA calls. The report exposes the
OS errno and marks the affected checks unavailable. Unexpected placement,
checksum or affinity restoration failures produce a failing exit status.

Each trial pins the calling OS thread to an allowed CPU and restores its
original affinity before returning. Trials run sequentially on that thread.
For each allowed memory node the example binds an anonymous
mapping before touching it, queries its policy and checks the observed node
of each touched page. With two CPU-associated allowed nodes it also reads
memory bound to the first node from the second node and checks interleaving
across both nodes. Placement is a momentary observation and can change later.
A memory-only node is checked using an allowed fallback CPU.

The benchmark repeatedly reads one aligned 64-bit word per 4 KiB page. The
reported byte count measures useful bytes read, and elapsed nanoseconds
include loop overhead. These figures describe this access pattern and do not
measure peak memory bandwidth. Local and remote times are null when the
corresponding experiment cannot be performed. The checksum verifies the
sampled values. The example does not change process-wide memory policy.

The checksum for every successful scan is 8192, calculated as
`(1048576 / 4096) * 32`. The useful byte count is 65536.
The `allowed_nodes` mask lists permitted memory nodes.
The `cpu_nodes` mask is the subset with available CPUs. The number of `trials`
is the number of allowed memory nodes attempted, plus two when at
least two of those nodes have known allowed CPUs. The additional trials
check remote access and interleaving. If CPU-to-node sysfs information is
missing, an allowed CPU is still used for placement checks. Local and remote
timings remain null when the corresponding CPU location cannot be established.
Affinity restoration is checked against the calling thread's original mask.
