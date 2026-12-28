# NUMA policy demonstration

Build `numa_demo.main` using the example manifest in `examples/numa`.
Run without arguments for a silent self-check. Use `--probe` to print
one JSON object. The demo selects the first node in the process's
`Mems_allowed_list` in procfs. The supported mask covers node IDs 0–63.

The demo requests a bind policy for an 8 KiB anonymous mapping, writes and
reads every byte, and checks the mapping's reported policy and node mask.
A successful probe looks like

~~~json
{"status":"verified","node":0,"mask":1,"bytes":8192,"policy":"bind","policy_verified":true,"resident_node":0,"errno":null}
~~~

Node and mask depend on the process's allowed memory nodes. After touching
the mapping, the demo queries the resident node at offsets 0 and 4096.
Both observed nodes must match the requested node. The query reports
placement at the time of observation, which can change later. If the
placement query is denied or unsupported, `resident_node` is null and
`errno` reports the error. In that case `verified` and
`policy_verified` describe the matching policy and checked data only. `bytes` is the requested mapping size. If policy installation or
query is denied or unavailable, status is `unavailable`,
`policy_verified` is false, and errno carries the reported Linux error.
If no supported node can be discovered, node, mask and errno are null.
Other errors or mismatched data and policy cause a nonzero exit.
