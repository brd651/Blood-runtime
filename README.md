# Blood-runtime-ext

**Linux x86-64 extensions for Blood 0.0.25** · version 2.0.0

Use the Blood standard library for tasks, threads, files, socket addresses, ordinary networking and synchronization. This workspace adds bounded admission, explicit cancellation and completion ownership, Linux batch I/O, cooperative scheduling, CPU and NUMA placement, and an optional static host.

Start with the [service example](examples/service/main.blood), the [package index](#use-the-libraries), or the [migration guide](docs/migration.md). The main package is `blood_runtime_ext`. The 27 focused `brt_*` packages can be selected individually.

## Build the workspace

On Linux x86-64 with 4 KiB pages, install the pinned Blood release and Clang 21. Set `BLOOD` and `BLOOD_CC` to the executable paths. Fetch the locked official `ratelimit` dependency once, then run the checks offline.

~~~sh
make fetch
make verify
~~~

See [build details](#build-from-source), [compatibility](docs/compatibility.md) and [validation](docs/validation.md). Strict kernel qualification is separate from the standard checks.

## What changed in 2.0

The extension now uses standard descriptor owners, socket addresses, the timer heap, rate limiting, byte operations and task workers. Thin forwarding APIs were removed. [Migration](docs/migration.md) covers the breaking changes. The Linux static host remains an optional build target.

## Earlier milestones

| Version | Guide | Example |
| --- | --- | --- |
| 0.3.0 | [Batch datagrams](docs/io.md) | [mmsg_demo](examples/mmsg/) |
| 0.4.0 | [epoll registrations, eventfd wakeups and monotonic timers](docs/events.md) | [events_demo](examples/events/) |
| 0.5.0 | [Scatter/gather datagrams, UDP segmentation, receive coalescing and packet timestamps](docs/io.md) | [offload_demo](examples/offload/) |
| 0.6.0 | [Asynchronous file operations with io_uring and an explicit blocking fallback](docs/asyncio.md) | [asyncio_demo](examples/asyncio/) |
| 0.7.0 | [Concurrent queues and shared memory mailboxes](docs/atomic.md) | [atomic_demo](examples/atomic/) |
| 0.8.0 | [CPU placement across permitted CPUs, physical cores and NUMA nodes](docs/topology.md) | [topology_demo](examples/topology/) |
| 0.9.0 | [Throughput, latency histograms, stress checks and benchmarks](docs/metrics.md) | [profile_demo](examples/profile/) |
| 1.0.0 | [API compatibility and Linux qualification](docs/compatibility.md) | [release checks](tests/qualify.py) |
| 1.0.1 | [Descriptor cleanup and cancellation checks](docs/validation.md#101) | [Package requirements](docs/manifests-1.0.txt) |
| 1.0.2 | [Error recovery and concurrency checks](docs/validation.md#102) | [Descriptor exhaustion and recovery](docs/lifecycle.md) |
| 1.1.0 | [Larger queues, drain deadlines and NUMA memory policies](docs/validation.md#110) | [Continuous runtime checks](examples/soak/) |
| 1.2.0 | [TCP and UDP sockets](docs/net.md) and [epoll deadlines and cancellation](docs/reactor.md) | [net_demo](examples/net/) |
| 1.3.0 | [Registered buffers and files](docs/fixed.md) | [fixed_demo](examples/fixed/) |
| 1.4.0 | [Cooperative task scheduling](docs/executor.md) | [executor_demo](examples/executor/) |
| 1.5.0 | [io_uring socket operations](docs/ringnet.md) | [ringnet_demo](examples/ringnet/) |
| 1.6.0 | [Network recovery](docs/recovery.md) and [NUMA measurements](docs/hardware.md) | [recovery_demo](examples/recovery/) and [hardware_demo](examples/hardware/) |
| 1.7.0 | [Unified event loop](docs/loop.md) | [loop_demo](examples/loop/) |
| 1.8.0 | [Parallel scheduling](docs/scheduler.md) | [scheduler_demo](examples/scheduler/) |
| 1.9.0 | [Cooperative synchronization](docs/sync.md) | [sync_demo](examples/sync/) |
| 1.10.0 | [Socket transport](docs/transport.md) | [transport_demo](examples/transport/) |
| 1.11.0 | [Runtime diagnostics](docs/observe.md) | [observe_demo](examples/observe/) |
| 1.12.0 | [Asynchronous filesystem operations](docs/filesystem.md) | [filesystem_demo](examples/filesystem/) |
| 1.13.0 | [Blocking work isolation](docs/blocking.md) | [blocking_demo](examples/blocking/) |
| 1.14.0 | [Resource limits and shared buffers](docs/resources.md) | [resources_demo](examples/resources/) |
| 1.15.0 | [Failure isolation and recovery](docs/resilience.md) | [resilience_demo](examples/resilience/) |

The [relay](docs/relay.md) combines event-driven backpressure with batched datagrams. The [reactor scale check](docs/scale.md) drives up to 1,024 event descriptors. Both have a short default check and a longer `--stress` run.

[Batch datagram I/O](docs/io.md#batch-datagrams) sends or receives up to 1,024 messages per Linux call. The static host implements `sendmmsg` and `recvmmsg` directly in Blood. Run `make mmsg` or see the [datagram example](examples/mmsg/main.blood).

[brt_memory](docs/memory.md) keeps records and byte buffers in fixed allocations while requests move through a queue. Run `make memory` for the example, compiler checks, address tests and a deferred write from a native Blood thread. For kernel-managed file I/O, use [brt_asyncio](docs/asyncio.md).

**Start with [the service demo](examples/service/main.blood) for a batch or [the recorder demo](examples/recorder/main.blood) for a long-running service's shutdown path.** The recorder uses synthetic inputs. It needs no capture hardware.

## Run the Linux kit

A qualified Linux archive includes source, the host object and the static examples. From the extracted directory, run these commands.

~~~sh
sha256sum -c SHA256SUMS
./prebuilt/bin/inspect_runtime
./prebuilt/bin/memory_demo
./prebuilt/bin/mmsg_demo
./prebuilt/bin/asyncio_demo
./prebuilt/bin/relay_demo --stress
BLOOD_THREADS=4 ./prebuilt/bin/atomic_demo --stress
(ulimit -n 64; ./prebuilt/bin/lifecycle_demo --stress)
BLOOD_THREADS=1 ./prebuilt/bin/runtime_demo
BLOOD_THREADS=5 ./prebuilt/bin/recorder_demo
make smoke
~~~

The first program prints CPU, memory, file descriptor and optional kernel capability readings. The batch completes six jobs with one retry. The recorder needs four input owners and a coordinator. With fewer than five slots it reports insufficient capacity. With five slots it demonstrates a delayed write that finishes after cancellation. The final report shows two completed jobs, two cancelled jobs and zero active bytes. One of the cancellations was a queue drop.

To exercise the new features on a Linux host with io_uring and NUMA support, run the following commands. The NUMA probe reports any missing policy or residency support in its JSON output.

~~~sh
BLOOD_THREADS=4 ./prebuilt/bin/atomic_demo --large-stress
./prebuilt/bin/asyncio_demo --drain-strict
./prebuilt/bin/net_demo --stress
./prebuilt/bin/fixed_demo --stress
./prebuilt/bin/executor_demo --stress
./prebuilt/bin/ringnet_demo --stress
./prebuilt/bin/recovery_demo --stress
./prebuilt/bin/hardware_demo --bench
./prebuilt/bin/numa_demo --probe
BLOOD_THREADS=4 ./prebuilt/bin/loop_demo --stress
BLOOD_THREADS=4 ./prebuilt/bin/scheduler_demo --stress
BLOOD_THREADS=4 ./prebuilt/bin/sync_demo --stress
BLOOD_THREADS=4 ./prebuilt/bin/transport_demo --stress
BLOOD_THREADS=4 ./prebuilt/bin/observe_demo --stress
BLOOD_THREADS=4 ./prebuilt/bin/filesystem_demo --stress
BLOOD_THREADS=4 ./prebuilt/bin/blocking_demo --stress
BLOOD_THREADS=4 ./prebuilt/bin/resources_demo --stress
./prebuilt/bin/placement_demo --stress
./prebuilt/bin/shared_demo --stress
BLOOD_THREADS=4 ./prebuilt/bin/resilience_demo --stress
timeout 90 ./prebuilt/bin/soak_demo --seconds 60
~~~

The executables use 4 KiB pages. The supervisor demo starts a local child using `/bin/true`. The smoke tests also need GNU Make, binutils and Python 3.10+ with Linux pidfd support. No Blood compiler is needed to run the kit.

## Build from source

Use the [latest stable Blood release](https://github.com/anomalyco/blood/releases/latest) pinned in [workspace.blood](workspace.blood) with its bundled standard library, Clang 21, GNU binutils with ld.bfd, Bash, awk, GNU Make, coreutils and Python 3.10+. Run in a writable local checkout. If your ZIP extractor discarded Unix file modes, run `chmod +x host/link-cc host/*.sh` first.

~~~sh
export BLOOD=/absolute/path/to/blood
export BLOOD_CC=/absolute/path/to/clang-21
make fetch
make verify
~~~

The build defaults to offline mode. Use a writable cache and a temporary directory with room for compiler objects. Keep `TMPDIR` outside the source workspace so temporary single-package builds stay isolated. For a small system temporary disk, set `TMPDIR` to a larger scratch directory before running Make. The tests use local child processes, CPU affinity, procfs, anonymous files, Unix sockets and disposable files. The default tests use local Unix socket pairs, IPv4 loopback and multicast membership and require permission to call `sendmmsg` and `recvmmsg`. TCP, UDP, IPv4 multicast and IPv6 loopback checks are required for strict qualification and packaging. The unified loop stress case needs at least 1,032 descriptors. No external network, privileged capture or installation step is required.

| Command | What it does |
| --- | --- |
| `make api` | Compare declarations, capabilities, dependency grants, FFI symbols and host signatures with the 2.0 baselines and reviewed additions. |
| `make lint` | Run the Blood linter across the entire workspace. |
| `make check` | Type-check and lint all packages, tests and demos. |
| `make test` | Check the workspace and run the native tests at scheduler widths one and four. Check interrupted waits in two isolated programs. |
| `make memory` | Exercise the memory package and demo, verify rejected programs and run the native checks in development and release modes. Blood workers exercise cooperative cancellation and writes to an anonymous memory file. |
| `make mmsg` | Run the datagram tests and host checks, then build, audit and run the static example using local Unix socket pairs. |
| `make examples` | Build and exercise all ordinary applications. |
| `make host` | Build and check the full host and direct entry path, exercise the static applications and audit linker maps. |
| `make verify` | Run all the above, including both build modes. |
| `make qualify` | Run verification, strict io_uring, UDP loopback, CPU placement, descriptor exhaustion and recovery, NUMA binding and page placement, and repeated queue and relay stress checks. |
| `make soak` | Run full qualification with a 600-second continuous check per build. Set `BRT_SOAK_SECONDS` to change the duration. |
| `make production` | Require real cross-node memory access and interleaving. Run the soak for an hour per build by default. |
| `make package` | Run strict qualification and package the source, memory-only workspace and Linux kit with SHA-256 checksums in `.work/dist/`. |
| `make smoke` | Match the Linux kit to its qualification record, then check and run the static executables. |

`make check`, `make test` and `make verify` require zero warnings and zero advisories, just like `make lint`. The verifier checks the full compiler report even when Blood exits successfully. Qualification and packaging require a successful verification.

Build results go in `.work/<blood-version>/` under `ordinary/` and `static/`, with `bfhost.o`, `links.json` and `linkmaps/` alongside them. Set `BRT_WORK` to override the build directory or `BRT_DIST` for archives. Use separate build directories per compiler.

## Use the libraries

Copy the selected package directories into a reviewed local workspace. Include them and the application in `workspace.blood`. Add a local path dependency using the package name. Paths are relative to the consumer manifest. The [service manifest](examples/service/package.blood) shows the complete setup. A consumer in `examples/service` can import the coordinator with this entry.

~~~blood
Dep { name: "blood_runtime_ext", source: .Path { path: "../../packages/runtime" }, caps: [] }
~~~

Select packages individually. Include `brt_system` alongside `brt_topology`. The application provides the clock, scheduler, filesystem or OS services it grants. Native adapters require explicit FFI permission. Review the [IPC manifest](examples/ipc/package.blood) and [providers](examples/ipc/main.blood) before enabling native access. Keep low-level code that uses `std.Unsafe` local.

| Import | Source and guide | Use |
| --- | --- | --- |
| `blood_runtime_ext` | [runtime](packages/runtime/) · [guide](docs/runtime.md) | Admission, deadlines, bounded batches, retry policy, shutdown and JSON reports |
| `brt_workers` | [workers](packages/workers/) · [guide](docs/workers.md) | Capacity plans, strided partitions, checked batches and publication-order collection |
| `brt_buffers` | [buffers](packages/buffers/) · [guide](docs/buffers.md) | Bounded FIFO queues, wait and loss policies, reusable leases and ring layout |
| `brt_memory` | [memory](packages/memory/) · [guide](docs/memory.md) | Owned records, fixed-length bytes, reusable storage and request completion keys |
| `brt_threads` | [threads](packages/threads/) · [guide](docs/threads.md) | Named OS threads, ordered joins and cleanup on partial startup |
| `brt_system` | [system](packages/system/) · [guide](docs/system.md) | CPU masks, resource estimates, capability policy and checked shared reads |
| `brt_net` | [net](packages/net/) · [guide](docs/net.md) | Nonblocking TCP and UDP with standard addresses, socket options and multicast |
| `brt_reactor` | [reactor](packages/reactor/) · [guide](docs/reactor.md) | Epoll, deadlines, cancellation and partial transfers |
| `brt_executor` | [executor](packages/executor/) · [guide](docs/executor.md) | Cooperative dispatch, timers, notifications, cancellation and joining |
| `brt_io` | [io](packages/io/) · [guide](docs/io.md) | Owned descriptors, memory files, batch datagrams, deadlines, transfers and descriptor passing |
| `brt_process` | [process](packages/process/) · [guide](docs/process.md) | Child pipes, exit status, bounded retries, signals and escalation |
| `brt_events` | [events](packages/events/) · [guide](docs/events.md) | epoll registrations, eventfd wakeups and monotonic timers |
| `brt_asyncio` | [asyncio](packages/asyncio/) · [guide](docs/asyncio.md) | Positioned file I/O, [registered buffers](docs/fixed.md), [socket I/O](docs/ringnet.md) |
| `brt_atomic` | [atomic](packages/atomic/) · [guide](docs/atomic.md) | Concurrent queues and shared memory mailboxes |
| `brt_topology` | [topology](packages/topology/) · [guide](docs/topology.md) | CPU placement across permitted CPUs, physical cores and NUMA nodes |
| `brt_numa` | [numa](packages/numa/) · [guide](docs/numa.md) | Anonymous mappings, [NUMA buffer pools](docs/placement.md) and page queries |
| `brt_metrics` | [metrics](packages/metrics/) · [guide](docs/metrics.md) | Throughput, latency histograms, stress checks and benchmarks |
| `brt_loop` | [loop](packages/loop/) · [guide](docs/loop.md) | Drive cooperative tasks, timers, cancellation, socket readiness and io_uring completion notifications with one epoll owner. |
| `brt_scheduler` | [scheduler](packages/scheduler/) · [guide](docs/scheduler.md) | Partition a batch among Blood workers, steal queued work and optionally place workers across permitted CPUs and nodes. |
| `brt_sync` | [sync](packages/sync/) · [guide](docs/sync.md) | Coordinate task steps with FIFO locks, permits, channels, barriers and selection across wait keys. |
| `brt_transport` | [transport](packages/transport/) · [guide](docs/transport.md) | Accept bursts with multishot io_uring. Reuse connection slots and receive storage, pace traffic and relay streams through a kernel pipe. |
| `brt_observe` | [observe](packages/observe/) · [guide](docs/observe.md) | Inspect live tasks, retain a bounded event trace and compare wait and dispatch latency against a baseline. |
| `brt_filesystem` | [filesystem](packages/filesystem/) · [guide](docs/filesystem.md) | Use aligned staging buffers for positioned file transfers and submit flushes through io_uring. |
| `brt_blocking` | [blocking](packages/blocking/) · [guide](docs/blocking.md) | Run blocking operations on dedicated OS threads with bounded submission, cancellation and completion notifications. |
| `brt_resources` | [resources](packages/resources/) · [guide](docs/resources.md) | Limit jobs, bytes and descriptors per group. Apply pressure thresholds, lease NUMA memory and pass variable-length frames through shared mappings. |
| `brt_shared` | [shared](packages/shared/) · [guide](docs/shared.md) | Bounded shared-memory frames |
| `brt_recovery` | [recovery](packages/recovery/) · [guide](docs/resilience.md) | Keep independent work moving during failures, restrict retries and measure recovery with deterministic failures. |
| `brt_guard` | [guard](packages/guard/) · [guide](docs/guard.md) | Linux sessions and parent-death signals |

The [host build guide](docs/host.md) describes static linking, direct entry, optional prebuilt object use and dependency checks. The static host uses fixed-address executables, static thread-local storage and a limited resolver. It is an opt-in build for qualified programs. Runtime code is written in Blood. The existing three assembly files handle Linux entry and ABI details. Bash and Python orchestrate builds and tests. Static examples link without libc, libatomic or libcrypto. The package does not include the application-specific crypto or device drivers.

## Provenance and coverage

BloodFlow supplied the host, direct-entry tools and ABI tests. BloodyiPerf supplied the worker budgeting, counter and affinity patterns. BloodyRewind supplied the file transfer, IPC, process lifecycle and ring ownership requirements. The [validation record](docs/validation.md) separates the tests run here from remaining workload and device checks. [Consumer checks](docs/consumers.md) can repeat the application trials on trusted local copies.

The upstream compiler is a separate dependency. [Blood notices](notices/blood/) accompany the standard library code used in the Linux kit. The original applications, compiler binaries, credentials and captured traffic are excluded from the distribution.
