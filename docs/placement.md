# Leased NUMA buffers

`brt_numa.LeasePool` owns a single anonymous mapping divided into
page-aligned slots. Each lease is a checked handle with a generation and a
per-pool random owner cookie. Acquire uses round-robin selection. Read and
write copy bytes within a slot and reject stale handles and out-of-range
access. Release clears the slot and invalidates the handle. Closing invalidates all handles and
reports false if leases were outstanding or unmapping failed.

A pool has one owner. Do not mutate it concurrently. Give each worker its own
pool or synchronize access to the entire owner. No raw pointer into the
mapping escapes. The cookie provides probabilistic 128-bit protection against
an old handle matching a later pool.

`LeasePool.open(count, bytes, node, pages)` accepts an optional node ID from
0 through 63. A supplied node is bound using mbind before any page is touched.
A denied bind fails the open. An omitted node uses the calling thread's
existing policy. Binding specifies a policy and does not independently verify
physical residency.

Page requests are Ordinary, Transparent, HugePreferred and HugeRequired.
Huge requests attempt explicit 2 MiB hugetlb mappings. HugePreferred falls
back to a transparent huge-page hint and then ordinary pages. HugeRequired
fails if the explicit mapping is unavailable. TransparentHint means madvise
accepted the hint. Actual huge-page allocation remains unverified. Query the actual
request outcome with `page_backing()`.

The silent placement demo runs one and four sequential trials on the calling
thread with separate ordinary pools and exercises reuse without requiring NUMA privileges. `--stress`
selects the first allowed memory node, requests a strict bind and transparent
hint, and verifies 64 leases. JSON reports the node, bound status, page mode,
lease count, reuse count and validity. Exit 77 reports unavailable binding.
The demonstration does not require reserved huge pages.
