# NUMA memory policy

Import `brt_numa` with FFI permission. Provide `brt_numa.Linux` and
`std.Unsafe` when calling the mapping operations. This Linux x86-64 package
uses existing syscall, allocation and errno interfaces.

`Mapping.anonymous(size)` creates a private anonymous mapping using the
existing thread policy. `Mapping.new(size, policy)` explicitly calls mbind
before any page access. It returns an OS error if Linux rejects the request,
including when a container blocks the syscall. The failed mapping is released.
No process or thread policy is changed.

Policies are Default, Bind with a nonzero 64-bit node mask, Preferred with
a node ID from 0 through 63, and Interleave with a nonzero mask. Bit N
represents node N. The kernel checks whether the requested nodes are online
and allowed. Preferred permits the kernel to allocate elsewhere when needed.
A successful policy call does not guarantee physical placement.

`mapping.policy()` queries the address policy with get_mempolicy. It can
return an OS error independently of mapping creation. The query does not
establish which node holds a page. `mapping.write(offset, bytes)` and
`mapping.read(offset, mut bytes)` reject out-of-range accesses and return
false without accessing memory. The mapping owns its pages until
`Mapping.close(move mapping)`, which consumes the owner and reports whether
munmap succeeded. Close each mapping on every exit path.

The native tests cover bounds, invalid policies, successful policy queries
where permitted, and explicit OS denial. Single-node machines cannot
qualify cross-node placement or interleaving performance.

`mapping.resident_node(offset)` queries the node holding the page containing
the byte at offset. Linux may fault an untouched page into memory to answer.
The observation is momentary and can change after migration. An out-of-range
offset returns Bounds. OS denial is returned explicitly.

See the [node probe](numa-demo.md) for an example using the current process's allowed memory nodes. [CPU placement](topology.md) and memory placement are independent. Pinning a worker does not move pages that it already owns.
