# Blood-runtime-ext 2.0 compatibility

The 28 library manifests share the runtime version. The source contract covers the documented Blood APIs on Linux x86-64 with 4 KiB pages and the latest stable Blood release pinned in [workspace.blood](../workspace.blood). Build every application and its dependencies with the same Blood compiler and standard library. Rebuild from source when changing the compiler or host. Keep the supplied host object with the build identified in the Linux kit's `prebuilt/build.json`.

This major release changes the coordinator namespace and replaces several wrappers with public Blood APIs. See [migration](migration.md) for the 1.15 to 2.0 changes. Earlier snapshots remain historical records. Version 2 has an independent baseline.

## Compiler policy

Use one compiler for development, tests and release qualification. Before starting a release, compare the workspace pin with the [latest upstream release](https://github.com/anomalyco/blood/releases/latest). When Blood ships a new stable version, update the pin with `blood toolchain use X.Y.Z` and run the full qualification on that version alone. Builds stay offline and never select an older version as a fallback. The [validation records](validation.md) retain the versions used for previous releases.

## Version policy

- Patch releases preserve documented source interfaces and behavior for supported inputs. Bug fixes can change erroneous results.
- Minor releases can add compatible operations and opt-in features. Removing or renaming a documented declaration, adding a required field, breaking exhaustive matches or tightening a documented caller obligation requires a major release.
- Private fields, compiler-generated layouts, example command lines, timing results and internal host entry points can change. The API check records some of these details conservatively so reviewers can assess their effects. The static host supports the Linux ABI subset in the [host guide](host.md).
- Public status and error values are part of the contract. A feature can be unavailable on a particular kernel or denied by local policy. Check the returned error and decide explicitly which fallback is acceptable.

## Choosing the right path

| Workload | Contract |
| --- | --- |
| [Event loop](events.md) | One poller owner. Remove registrations before closing borrowed descriptors. Signal a wake descriptor for cancellation. |
| [Datagrams](io.md) | Preserve partial batch progress and inspect truncation. UDP offload and timestamps depend on Linux and the network path. |
| [File I/O](asyncio.md) | One queue owner. Use positioned files. Keep descriptors open until completion. Use `drain_until` to bound a wait. An expired deadline leaves outstanding requests owned by the queue. Blocking fallback requires explicit opt-in. |
| [Shared state](atomic.md) | A shared queue takes one producer and one consumer. MultiQueue supports multiple producers and consumers but can stall behind a paused owner. Use ordinary, naturally aligned memory. |
| [Placement](topology.md) | Plan within the inherited mask. Pin and restore the same OS thread. The planner selects CPUs. |
| [Memory placement](numa.md) | Apply an explicit range policy before access. Check both the effective policy and the residency of touched pages. |
| [Profiling](metrics.md) | Percentiles are estimates from logarithmic buckets. Compare samples on the same target with the same configuration. |

## Release checks

Run `make api` to compare declarations, effects, host exports and [package permissions](manifests-2.0.txt) against the [2.0 API snapshot](api-2.0.txt). The compiler supplies the declarations. The manifest check distinguishes path dependencies from official Blood packages. It records runtime capabilities, explicit FFI grants and symbol lists. The release inventory includes the official dependency lock. Each later minor release records its additions while preserving earlier 2.x entries.

Use `python3 tests/api.py --write` only after reviewing intentional API changes. Check the diff and run `make api` again with the pinned compiler.

`make verify` runs the compiler check and workspace lint first. Any warning or advisory stops verification before a qualification record can be issued. The remaining checks cover the API, both scheduler widths, ordinary programs, the native host and the static ELF files. The link audit checks that the generated x86-64 ring code still has 32-bit index transfers and ordering fences. This check is specific to the pinned compiler. It cannot establish correctness on other processors or compilers.

`make qualify` runs verification and then requires real io_uring, IPv4 and IPv6 loopback, UDP offload options, nanosecond timestamps, two allowed CPUs and enough descriptors for 1,024 eventfds plus the poller and process streams. Use a soft descriptor limit of at least 1,032. Two checks lower the limit to 64 inside a child process. One scales the event loop down to the available descriptors. The other requires descriptor exhaustion, the correct OS errors and successful wake delivery after freeing one slot. A missing required feature fails qualification. The normal verification path still permits an explicit fallback in the file example.

Starting with 1.0.2, `make test` and `make verify` build two isolated Blood programs to check an interrupted wait. Only [the deterministic retry test](../tests/poll/main.blood) replaces `poll`. The [signal test](../tests/interrupt/main.blood) uses the real system call and directs SIGUSR1 to the waiting thread. Both tests run with a five-second timeout. Each strict round also runs [atomic queue checks](atomic.md#stress-qualification) with four workers and [descriptor lifecycle checks](lifecycle.md) for 1,000 cycles.

Starting with 1.1.0, strict qualification requires the [pipe drain check](drain-demo.md), the [large concurrent queue](queue-stress.md), and an [8 KiB NUMA probe](numa-demo.md) with a matching bind policy and two resident pages on the chosen node. It needs an allowed memory node with ID 0 through 63. Hosts that deny `mbind` or `get_mempolicy` can run `make verify`. A strict result requires the actual placement observations. The [continuous check](soak.md) runs in each build. Choose one to 86,400 seconds per process with `BRT_SOAK_SECONDS`.

Each strict round also exercises the following features.

- 1.2.0 adds [TCP and UDP sockets](net.md) and [epoll deadlines and cancellation](reactor.md). Create IPv4 and IPv6 sockets, tune them and join multicast groups. The reactor handles nonblocking connect, accept and transfers with deadlines, cancellation and partial byte counts.
- 1.3.0 adds [Registered buffers and files](fixed.md). Use a limited pool of io_uring buffers. Forward the bytes from a completed read to a write without copying them through an application buffer.
- 1.4.0 adds [Cooperative task scheduling](executor.md). Dispatch tasks in FIFO order, set timers and wait on notifications. Cancel a task tree and join its terminal tasks to recover capacity.
- 1.5.0 adds [io_uring socket operations](ringnet.md). Submit individual sends and receives or keep one multishot datagram receive active with a registered socket and recycled buffers.
- 1.6.0 adds [Network recovery](recovery.md) and [NUMA measurements](hardware.md). Force a connection refusal, cancellation, timeout and partial transfer, then reconnect. Sample descriptor counts during the soak. Check per-node placement, CPU affinity and access times on the target hardware.
- 1.7.0 adds [Unified event loop](loop.md). Drive cooperative tasks, timers, cancellation, socket readiness and io_uring completion notifications with one epoll owner.
- 1.8.0 adds [Parallel scheduling](scheduler.md). Partition a batch among Blood workers, steal queued work and optionally place workers across permitted CPUs and nodes.
- 1.9.0 adds [Cooperative synchronization](sync.md). Coordinate task steps with FIFO locks, permits, channels, barriers and selection across wait keys.
- 1.10.0 adds [Socket transport](transport.md). Accept bursts with multishot io_uring. Reuse connection slots and receive storage, pace traffic and relay streams through a kernel pipe.
- 1.11.0 adds [Runtime diagnostics](observe.md). Inspect live tasks, retain a bounded event trace and compare wait and dispatch latency against a baseline.
- 1.12.0 adds [Asynchronous filesystem operations](filesystem.md). Use aligned staging buffers for positioned file transfers and submit flushes through io_uring.
- 1.13.0 adds [Blocking work isolation](blocking.md). Run blocking operations on dedicated OS threads with bounded submission, cancellation and completion notifications.
- 1.14.0 adds [Resource limits and shared buffers](resources.md). Limit jobs, bytes and descriptors per group. Apply pressure thresholds, lease NUMA memory and pass variable-length frames through shared mappings.
- 1.15.0 adds [Failure isolation and recovery](resilience.md). Keep independent work moving during failures, restrict retries and measure recovery with deterministic failures.
- The 1.14 checks include [NUMA pool placement](placement.md) and [shared frames](shared.md).

The event loop requires an epoll-compatible io_uring descriptor. The transport workload also requires splice and multishot accept. Run strict checks on a writable Linux filesystem supporting O_TMPFILE and aligned O_DIRECT transfers. Allow io_uring registration and sufficient locked memory for the registered buffers.
The socket test requires multishot receive and provided buffers.
Use `make production` to require two CPU-associated NUMA nodes and verified remote and interleaved access.

Set `BRT_ROUNDS` to change the number of stress iterations per build. It defaults to three. For example, `BRT_ROUNDS=10 make qualify` runs ten iterations each on the ordinary and static executables. The resulting `qualification.json` in the build directory records the kernel, compiler, executable hashes, workload results and timings. See [validation](validation.md) for the release run and workload limits.

## Packaging

Starting with 1.0.1, `make package` runs `make qualify`. A failed verification or strict run invalidates the previous qualification in that build directory. The source manifest covers the build inputs, executable modes and every API and manifest baseline. Historical reports and user guides can be updated after testing.

The packager compares those inputs, the compiler versions, host object and executable hashes against the verified and qualified build. It also checks the recorded workload results. A mismatch stops packaging. The Linux archive includes `prebuilt/qualification.json`. Run `sha256sum -c SHA256SUMS` and `make smoke` from the extracted directory to check it against the shipped files. Use a fresh build directory per compiler and avoid concurrent builds sharing that directory.
