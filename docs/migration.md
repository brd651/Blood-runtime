# Migrating from Blood-runtime 1.15

Version 2.0 targets Linux x86-64 and Blood 0.0.25. Rebuild all dependencies with the same compiler. Use the [example manifests](../examples/service/package.blood) as a starting point. Change paths pointing into the checkout from `blood-runtime` to `blood-runtime-ext` and keep the selected directories under `packages/`. Change the coordinator dependency and namespace to `blood_runtime_ext`.

## Public changes

| Old API | Use in 2.0 |
| --- | --- |
| `blood_runtime` | `blood_runtime_ext`. Admission, batch, report, shutdown, deadline and interval APIs remain in the coordinator. |
| `brt_atomic.Word` | `std.sync.Atomic<u64>`. Map `add`, `and` and `or` to `fetch_add`, `fetch_and` and `fetch_or`. They return the previous value. Keep the original memory orderings. |
| `brt_workers.ordered` and `unordered` | `std.tasks.for_n_bounded` and `for_n_unordered`. Reject zero workers before calling. Positive widths return results directly or complete the callback batch. |
| `Counter`, `counter`, `publish` and `read` | `std.sync.CachePadded<std.sync.Atomic<u64>>` with release stores and acquire loads. |
| `Stop`, `stop_flag`, `stop` and `stopping` | `std.sync.Atomic<bool>` initialized to false with the same release and acquire pair, or a standard cancellation token for scoped tasks. |
| `brt_process.spawn` and `watch` | `std.sys.spawn_io` and `std.sys.Signals.open`. Keep the runtime for retry policy and escalation. |
| `brt_system.probe`, `snapshot` and `entitlement` | `std.sys.caps_snapshot`, `std.sys.HostTelemetry.sample` and `std.sys.effective_entitlement`. |
| `brt_system.map_shared`, `sequence_store`, `sequence_store16` and `sequence_store32` | `std.sys.mmap_shm_rw_fd` and `SharedRwPin.store_u64_le`, `store_u16_le` or `store_u32_le`. The checked optional loads remain. |
| `brt_net.Address` and both conversion functions | Use `std.sys.SocketAddr` end to end in net, reactor and batch I/O. Construct with `v4`, `v6` or `v6_scoped`. Preserve the scope ID for link-local addresses. |
| `brt_io.Handle` and `brt_filesystem.File` internals | The owner stores a linear `std.os.Fd`. Borrow via `brt_io.fd(h)` or `brt_io.raw(h)`. Never adopt a borrowed number a second time. |

Provide `std.os.Libc` at the entry point for `brt_io.close`, `brt_filesystem.File.close`, standard descriptor operations, socket options and reactor transfers. Keep the relevant Linux service and `std.Unsafe` for Linux-specific calls. This also affects functions that defer a close. See the [network example](../examples/net/main.blood).

Standard socket operations may retry interrupted calls. The connected UDP send and receive paths still issue a Linux call for zero-length buffers. Positioned writes reject append-mode descriptors with `EINVAL`. Preserve partial-result handling and review native service declarations against the [new snapshot](api-2.0.txt). Applications should provide only the effects they use.

### Copying and cleanup

`blood_runtime_ext.Stats`, `brt_executor.TaskInfo`, `brt_system.CpuMask` and `brt_system.ResourceLimits` no longer copy implicitly. Borrow them for reads, move them to transfer ownership, or use `.clone()` for an independent snapshot. A copied `FixedBuffer` or NUMA `Lease` still refers to the same slot. Releasing that slot invalidates every copy.

If setup and cleanup both fail, `FixedQueue.open` and `Net.open` return the cleanup error. This lets callers detect a failed rollback.

## Package selection

- The default coordinator keeps bounded admission, repeatable attempts, phase-preserving intervals, drain deadlines and terminal outcomes. Use the regular Blood scheduler for generic parallel jobs. Choose `brt_scheduler` for topology placement and explicit lane and steal statistics.
- Use `std.sys.Poll` for ordinary readiness and `std.sys.Uring` for compatible socket work. Choose `brt_events` for Linux one-shot registrations, generation checks and counter descriptors. Choose `brt_asyncio` for fixed resources, multishot accept, aligned files and explicit completion ownership.
- The descriptor APIs keep native Linux batch datagrams, descriptor transfer, UDP offload metadata and deadlines. Atomic frame publication, pending-request lifetimes and NUMA residency checks remain in the focused libraries.
- `brt_transport` depends on the [official ratelimit package](https://github.com/anomalyco/blood/tree/v0.0.25/pkg/ratelimit). Its pacer consumes only the available part of a request and clamps backwards time. Run `make fetch` once for this checkout. A separate workspace importing transport must resolve the official dependency in its own lockfile.
- `brt_blocking` no longer imports asyncio, `brt_recovery` no longer imports executor and `brt_transport` no longer imports io or net. Declare direct dependencies for any package your application itself uses.
- The capture, DNS, HTTP and storage extension adapters still use `brt_events`, `brt_resources` or `brt_blocking`. For an existing v2.0.0 extension checkout that expects a sibling named `blood-runtime`, use that checkout path or update the relative paths. Pass `RUNTIME=../blood-runtime-ext` for the optional static build. Its host ABI and link checks are separate from the coordinator API.

Use the independent [manifest baseline](manifests-2.0.txt) when reviewing a migration. The 1.x files document earlier contracts. The [build targets](../README.md#build-from-source) separate normal verification from hardware qualification.
