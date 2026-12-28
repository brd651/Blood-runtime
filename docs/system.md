# Linux system adapters

The independent `packages/system` package provides CPU masks and file-backed shared sequence operations.

- `allowed()` returns the calling OS thread's CPU mask. `CpuMask.count()` and `contains(cpu)` inspect sparse masks.
- `pin(cpu)` verifies membership before narrowing the current thread. It returns the previous mask. `restore(mask)` must run on the same OS thread. Both operations report errors. Thread migration between calls invalidates this contract, so use a dedicated OS thread or a caller-controlled thread boundary. Always handle restoration failure.
- `std.sys.HostTelemetry.sample()` uses Blood's HostTelemetry service. `std.sys.effective_entitlement(snapshot)` computes effective CPU entitlement. The snapshot includes platform-dependent signals, which may be unknown. Use explicit Libc and HostTelemetry providers where required.
- `std.sys.mmap_shm_rw_fd(fd)` returns Blood's linear shared mapping. Close it with `std.SharedReadWriteMap.close`. Obtain a pin using `pin_shared(map.handle())`, release the pin using `std.SharedRwPin.release` before closing the map.
- `SharedRwPin.store_u16_le/store_u32_le` and `sequence_load16/32` operate on pinned mappings. Use `store_u64_le` and `sequence_load` for 64 bits. Stores reject unaligned and out-of-range offsets. Loads return an optional value and reject misaligned, out-of-range and wrapping offsets with `None`. The file must remain at least as large as the mapping. Truncation can cause SIGBUS. Interprocess protocols need separate synchronization and validation.

The affinity adapter supports up to 1024 CPU IDs. Kernel rejection of the fixed-size mask is reported. The package uses native calls for affinity and Blood's standard mapping implementation. It targets Linux x86-64. Mapping a virtual filesystem layer may fail. Tests exercise real current-thread pinning and restoration, sparse masks, telemetry and two mappings of a temporary file.

## Resource limits and scoped affinity

`resource_limits()` needs `std.sys.Fs` and returns a read-only `ResourceLimits` snapshot. It reads the process descriptor count and soft/hard descriptor limits from procfs, physical and available memory from meminfo, and cgroup v2 memory usage and limits. The limit is the smallest readable limit among the current cgroup and its visible ancestors under `/sys/fs/cgroup`. Missing, denied, malformed and unlimited values are represented by `None`. The descriptor count may include the descriptor used to enumerate the directory. Host memory values describe the host view and can exceed container limits. Alternate cgroup mount layouts and hidden ancestors may leave cgroup values unavailable.

`summarize(snapshot)` returns effective runnable CPU count, cgroup task count and limit, throttled time and memory pressure using Blood telemetry. A zero cgroup limit in this summary can mean unlimited or unavailable. Use raw telemetry and the optional fields of `ResourceLimits` when needed.

`with_pin(cpu, callback)` saves the mask, pins the current thread, runs a synchronous callback and restores the mask. A restoration failure is returned. A deferred restoration is attempted if the callback traps. The callback must not suspend, yield, or transfer execution to another OS thread. Use a dedicated thread for callbacks that perform blocking operations. The explicit `pin` and `restore` APIs remain available for caller-managed lifetimes.

Native tests cover these operations. The resource test assumes a Linux environment with readable procfs. The shared mapping tests use two mappings in one process and check aligned widths and invalid stores.

## Inspect example

The `examples/inspect` workspace member imports the system and worker packages by path. Run `blood build --release inspect_runtime.main -o inspect_runtime` at the workspace root. The program prints JSON with current affinity count, runnable task width, carrier limit, a sample worker budget, descriptor limits and memory readings. Unknown values appear as JSON null. The sample requests four workers and reserves one slot.

The example runs with both ordinary linking and the optional Linux host. The values depend on the machine and environment.

## Admission estimates

`headroom(snapshot, reserve_fds, reserve_bytes)` subtracts process descriptor usage and caller reserves, flooring each result at zero. The memory estimate uses the lowest known value from host available memory and cgroup headroom. Each visible cgroup's hard limit is compared to current usage at that same level, including siblings at an ancestor. A missing measurement cannot lower the estimate. Hidden ancestors, unreadable limits and concurrent allocations can make the estimate optimistic.

`room.check(fds, bytes)` returns `Insufficient` for a known shortage, `Unknown` when a needed estimate is absent and `WithinEstimate` otherwise. Always handle allocation and open failures.

`std.sys.caps_snapshot()` reads Blood's optional kernel capability snapshot using the caller's Caps provider. Use `availability(.Some(snapshot), feature)` for available, unavailable or denied results. Pass `.None` for a skipped probe, which returns unknown. The inspect example prints epoll and io_uring results and the resource estimates. Permission to use one facility says nothing about another. A transient failure can appear as unavailable.
