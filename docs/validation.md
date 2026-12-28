# Runtime validation history

These reports record completed releases. Current builds use only the [pinned compiler](compatibility.md#compiler-policy).

## 2.0.0

[Linux x86-64 qualification report](releases/2.0.0/qualification-0.0.25.json) using Blood 0.0.25 and Clang 21. All 184 native tests passed with one scheduler thread in development mode and four in release mode with underflow guards. Both runs included the connected UDP empty-datagram regression. The API checks cover 671 Blood declarations, 187 host exports and 28 package manifests.

The 37 ordinary programs and 38 static executables passed verification. The link audit checks the two submission stores and their intervening fence in `sqe_publish`. Strict qualification ran 3 stress rounds and a 2-second soak in each build mode. This run did not require multiple NUMA nodes or a production-length soak.

All six tagged extension libraries at v2.0.0 built and ran their static demos with this host. A separate workspace exercised the capture, DNS, HTTP and storage runtime adapters. All seven adapter tests passed in each native configuration.

Blood 0.0.25 reported zero errors, warnings or advisories across the workspace with no suppressions. After the 479 warnings were fixed, 70 advisories remained. They covered 38 types without an explicit copy policy, 6 large types that copied implicitly, 16 discarded results and 10 loops with manual completion flags. Regression tests cover independent snapshots and intervals, plus stale copies of registered buffers and NUMA leases.

Verification reads the complete JSON lint report. In separate copies of the workspace, one unused binding and one missing copy annotation each stopped verification and invalidated both release records. The advisory alone caused Blood to exit successfully, so checking only its exit code would have missed it.

The ordinary and static runs also sent the memory example's output to `/dev/full` and verified its failure status and diagnostic on standard error. Additional checks covered four more output failures and two invalid arguments in each build mode.

## 1.15.0

[Blood 0.0.25 report](releases/1.15.0/qualification-0.0.25.json) on Linux x86-64 under WSL2 with 4 KiB pages and Clang 21.1.8. All 172 native tests passed with one and four scheduler threads. The API check retained the earlier contracts and counted 700 Blood declarations and 187 host exports.

`BRT_ROUNDS=10 BRT_SOAK_SECONDS=120 make package` passed for 37 ordinary programs and 38 static executables. All static link maps passed the audit. The ordinary and static soaks completed 640,793 and 562,898 cycles respectively.

The [supervisor check](resilience.md) exercised group isolation, bounded retries, a single recovery probe, stale completions, grace periods and uncertain results. The failure schedule was deterministic. The eventfd wake used the Linux kernel.

The optimized four-thread build also passed all 172 tests with underflow guards. Each of the 20 stress rounds checked 17 feature probes. Across both soaks, the processes completed 9,629,528 writes and ended with their original descriptor counts. These are bounded checks.

A separate constrained run passed all 17 probes three times per build with one and four scheduler threads. Each process had one allowed CPU except the hardware benchmark, which had two. The descriptor limit was 64 except for the 1,024-wait loop, which received 1,100.

WSL2 exposed one NUMA node. Remote NUMA placement, interleaving, reserved huge pages, physical network devices and application deployments remain unverified. The Linux kit's hardware probe rejected `--require-multi` on this host. The longer `make production` run requires a multi-node system.

## 1.14.0

[Blood 0.0.25 report](releases/1.14.0/qualification-0.0.25.json) on Linux x86-64 under WSL2 with 4 KiB pages and Clang 21.1.8. All 168 native tests passed with one and four scheduler threads. The API check retained the earlier contracts and counted 680 Blood declarations and 187 host exports.

`BRT_ROUNDS=3 BRT_SOAK_SECONDS=2 make package` passed for 36 ordinary programs and 37 static executables. All static link maps passed the audit. The ordinary and static soaks completed 9,732 and 9,192 cycles respectively.

The [resource budget](resources.md) returned to zero after 20,000 reservations and releases. The [shared mapping](shared.md) transferred 10,000 frames containing 637,923 bytes. The [NUMA check](placement.md) bound a pool on node 0 and verified 64 leases. A transparent huge-page hint does not confirm the physical page size.

## 1.13.0

[Blood 0.0.25 report](releases/1.13.0/qualification-0.0.25.json) on Linux x86-64 under WSL2 with 4 KiB pages and Clang 21.1.8. All 159 native tests passed with one and four scheduler threads. The API check retained the earlier contracts and counted 639 Blood declarations and 187 host exports.

`BRT_ROUNDS=3 BRT_SOAK_SECONDS=2 make package` passed for 33 ordinary programs and 34 static executables. All static link maps passed the audit. The ordinary and static soaks completed 11,645 and 9,150 cycles respectively.

The [blocking worker check](blocking.md) exercised a full pool, cancellation, completion notification and file I/O. Eight operations reached completion, including one cancellation.

## 1.12.0

[Blood 0.0.25 report](releases/1.12.0/qualification-0.0.25.json) on Linux x86-64 under WSL2 with 4 KiB pages and Clang 21.1.8. All 157 native tests passed with one and four scheduler threads. The API check retained the earlier contracts and counted 617 Blood declarations and 187 host exports.

`BRT_ROUNDS=3 BRT_SOAK_SECONDS=2 make package` passed for 32 ordinary programs and 33 static executables. All static link maps passed the audit. The ordinary and static soaks completed 9,350 and 8,310 cycles respectively.

The [file check](filesystem.md) completed eight buffered and direct I/O operations including flushes and rejected an unaligned request. A separate cleanup test checks that only pending descriptors are closed on a drain failure.

## 1.11.0

[Blood 0.0.25 report](releases/1.11.0/qualification-0.0.25.json) on Linux x86-64 under WSL2 with 4 KiB pages and Clang 21.1.8. All 154 native tests passed with one and four scheduler threads. The API check retained the earlier contracts and counted 593 Blood declarations and 187 host exports.

`BRT_ROUNDS=3 BRT_SOAK_SECONDS=2 make package` passed for 31 ordinary programs and 32 static executables. All static link maps passed the audit. The ordinary and static soaks completed 11,132 and 9,325 cycles respectively.

The [trace check](observe.md) followed 3,000 dispatches, 1,000 waits, 1,000 cancellations and 1,000 failures. The bounded trace retained the newest 256 events. All tracked bytes were released.

## 1.10.0

[Blood 0.0.25 report](releases/1.10.0/qualification-0.0.25.json) on Linux x86-64 under WSL2 with 4 KiB pages and Clang 21.1.8. All 151 native tests passed with one and four scheduler threads. The API check retained the earlier contracts and counted 571 Blood declarations and 187 host exports.

`BRT_ROUNDS=3 BRT_SOAK_SECONDS=2 make package` passed for 30 ordinary programs and 31 static executables. All static link maps passed the audit. The ordinary and static soaks completed 11,296 and 7,472 cycles respectively.

The [transport check](transport.md) relayed 5,000 bytes in 1,000 splice rounds, used 1,000 buffer leases and accepted eight loopback connections before draining a multishot cancellation. A synthetic completion queue checks cleanup after a failed drain.

## 1.9.0

[Blood 0.0.25 report](releases/1.9.0/qualification-0.0.25.json) on Linux x86-64 under WSL2 with 4 KiB pages and Clang 21.1.8. All 146 native tests passed with one and four scheduler threads. The API check retained the earlier contracts and counted 530 Blood declarations and 187 host exports.

`BRT_ROUNDS=3 BRT_SOAK_SECONDS=2 make package` passed for 29 ordinary programs and 30 static executables. All static link maps passed the audit. The ordinary and static soaks completed 10,401 and 8,676 cycles respectively.

The [synchronization check](sync.md) accounted for 400 operations, 300 notifications and 100 cancellations on the cooperative executor.

## 1.8.0

[Blood 0.0.25 report](releases/1.8.0/qualification-0.0.25.json) on Linux x86-64 under WSL2 with 4 KiB pages and Clang 21.1.8. All 142 native tests passed with one and four scheduler threads. The API check retained the earlier contracts and counted 472 Blood declarations and 187 host exports.

`BRT_ROUNDS=3 BRT_SOAK_SECONDS=2 make package` passed for 28 ordinary programs and 29 static executables. All static link maps passed the audit. The ordinary and static soaks completed 11,087 and 8,967 cycles respectively.

Each [scheduling run](scheduler.md) computed 4,096 jobs. The checks compare the results to a sequential calculation. Work stolen and worker overlap depend on the host.

## 1.7.0

[Blood 0.0.25 report](releases/1.7.0/qualification-0.0.25.json) on Linux x86-64 under WSL2 with 4 KiB pages and Clang 21.1.8. All 139 native tests passed with one and four scheduler threads. The API check retained the earlier contracts and counted 466 Blood declarations and 187 host exports.

`BRT_ROUNDS=3 BRT_SOAK_SECONDS=2 make package` passed for 27 ordinary programs and 28 static executables. All static link maps passed the audit. The ordinary and static soaks completed 10,054 and 8,520 cycles respectively.

The [event loop](loop.md) completed 1,024 descriptor waits, one timer and an io_uring write in one driver. A separate test checks the timer and stop paths after an interrupted wait.

## 1.6.0

[Blood 0.0.25 report](releases/1.6.0/qualification-0.0.25.json) on Linux x86-64 under WSL2 with 4 KiB pages and Clang 21.1.8. All 135 native tests passed with one and four scheduler threads and in an optimized four-thread run with underflow guards. The API check retained previous contracts and counted 442 Blood declarations and 187 host exports.

`BRT_ROUNDS=10 BRT_SOAK_SECONDS=120 make package` passed for 26 ordinary programs and 27 static executables. All static link maps passed the audit. The ordinary and static processes completed 679,318 and 604,022 soak cycles respectively.

The [recovery runs](recovery.md) completed 640 cycles across the two builds. Each cycle forced a refused connection, timer retry, cancellation, timeout and partial stream read, then reconnected and verified 4 KiB in each direction. Descriptor counts matched after shutdown.

In a separate constrained run, each build passed ten rounds of the six new workloads. Each process had one allowed CPU and a 64-descriptor limit. In isolated source copies the API checker refused to record a changed 1.2 signature or extra FFI permission as a 1.6 addition.

Inspection of the optimized static `fixed_demo` and `ringnet_demo` binaries found 32-bit index stores following ordering fences in the submission and completion routines. Both completion paths also showed a 32-bit load followed by a fence. These observations apply to this compiler and architecture.

The two [continuous checks](soak.md) completed 1,283,340 cycles and verified 10,266,720 writes in total. The descriptor count stayed at its starting value across 2,507 intermediate observations. These measurements cover a bounded run. They cannot establish long-term memory usage.

The [hardware check](hardware.md) verified every page of a bound 1 MiB mapping on node 0 and restored the calling thread's CPU affinity after each trial. WSL2 exposed one NUMA node. `--require-multi` exited with status 2 as expected. A separate `make production` run stopped at that requirement and left no qualification report. Remote access and interleaving remain untested. Run `make production` on a multi-node Linux x86-64 machine to require both measurements and the longer soak. Physical NIC throughput, device drivers and consumer applications were outside this run.

## 1.5.0

[Blood 0.0.25 report](releases/1.5.0/qualification-0.0.25.json) on Linux x86-64 under WSL2 with 4 KiB pages and Clang 21.1.8. All 135 native tests passed with one and four scheduler threads and in an optimized four-thread run with underflow guards. The API check retained previous contracts and counted 441 Blood declarations and 187 host exports.

`BRT_ROUNDS=3 BRT_SOAK_SECONDS=2 make package` passed for 24 ordinary programs and 25 static executables. All static link maps passed the audit. The ordinary and static processes completed 13,475 and 12,000 soak cycles respectively.

[Socket I/O](ringnet.md) exercised empty and oversized datagrams, then delivered eight checked payloads on a multishot receive. Each stress run checked buffer recycling, cancellation, a registered socket and individual sends and receives on local Unix datagram sockets.

## 1.4.0

[Blood 0.0.25 report](releases/1.4.0/qualification-0.0.25.json) on Linux x86-64 under WSL2 with 4 KiB pages and Clang 21.1.8. All 133 native tests passed with one and four scheduler threads and in an optimized four-thread run with underflow guards. The API check retained previous contracts and counted 430 Blood declarations and 187 host exports.

`BRT_ROUNDS=3 BRT_SOAK_SECONDS=2 make package` passed for 23 ordinary programs and 24 static executables. All static link maps passed the audit. The ordinary and static processes completed 15,029 and 12,300 soak cycles respectively.

Each [executor](executor.md) round completed 400 tasks and cancelled 200 tasks. The checks accounted for 400 notification wakes and 400 timer wakes, including cancellation of related tasks and reuse after joining.

## 1.3.0

[Blood 0.0.25 report](releases/1.3.0/qualification-0.0.25.json) on Linux x86-64 under WSL2 with 4 KiB pages and Clang 21.1.8. All 126 native tests passed with one and four scheduler threads and in an optimized four-thread run with underflow guards. The API check retained previous contracts and counted 401 Blood declarations and 187 host exports.

`BRT_ROUNDS=3 BRT_SOAK_SECONDS=2 make package` passed for 22 ordinary programs and 23 static executables. All static link maps passed the audit. The ordinary and static processes completed 14,529 and 12,023 soak cycles respectively.

[Registered I/O](fixed.md) exercised 64 reads per stress round and forwarded every completed buffer to a write without an application payload copy. The strict run also required ordinary file descriptors and continued to use the registered file after closing the original descriptor.

## 1.2.0

[Blood 0.0.25 report](releases/1.2.0/qualification-0.0.25.json) on Linux x86-64 under WSL2 with 4 KiB pages and Clang 21.1.8. All 122 native tests passed with one and four scheduler threads and in an optimized four-thread run with underflow guards. The API check retained previous contracts and counted 386 Blood declarations and 187 host exports.

`BRT_ROUNDS=3 BRT_SOAK_SECONDS=2 make package` passed for 21 ordinary programs and 22 static executables. All static link maps passed the audit. The ordinary and static processes completed 12,899 and 10,744 soak cycles respectively.

[TCP and UDP loopback](reactor.md) passed on IPv4 and IPv6. Every stress run exercised multicast on IPv4 loopback, socket options, a timeout and cancellation. A separate regression checked that a refused connection reports the pending socket error.

## 1.1.0

Blood 0.0.24 and 0.0.25 each passed all 114 native tests at scheduler widths one and four, plus all 114 optimized tests at width four with underflow guards. Concurrency cases need four workers. The eight-package legacy subset passed all 66 tests at both widths on 0.0.22. The Linux x86-64 runs used WSL2, 4 KiB pages and Clang 21.1.8.

Both compilers passed `BRT_ROUNDS=10 BRT_SOAK_SECONDS=60 make package`. Each built 20 ordinary programs and 21 static executables, including the direct-entry line counter. The link audit found no dynamic dependencies and verified the shared io_uring completion code used by polling and draining.

| Report | Ordinary cycles in 60 s | Static cycles in 60 s |
| --- | ---: | ---: |
| [Blood 0.0.24](releases/1.1.0/qualification-0.0.24.json) | 327,550 | 286,419 |
| [Blood 0.0.25](releases/1.1.0/qualification-0.0.25.json) | 331,008 | 301,259 |

Across these four [continuous runs](soak.md), the runtime completed 1,246,236 cycles, transferred 1,276,145,664 queue values and checked 9,969,888 writes against the corresponding memory pages and file contents. Every process finished with the same number of open descriptors it started with. These short runs exercise resource reuse. They do not establish long-term memory behavior or production throughput.

| Feature | Evidence |
| --- | --- |
| [Local queues](atomic.md) | Both queue types filled and drained at 1,048,576 slots. Tests also advanced counters through unsigned 64-bit rollover. In 40 stress rounds, two producers and two consumers delivered 4,800,000 values. Each round verified all 120,000 IDs exactly once. |
| [Deadline-aware draining](drain-demo.md) | All 40 runs timed out with a live pipe read, resumed, checked the retained result of a separate fast operation and verified cancellation of a stalled read. The existing cancellation stress test submitted 1,280 requests, with 1,270 cancelled writes and 10 writes that finished first. |
| [NUMA memory](numa-demo.md) | All four builds bound two pages to node 0 and verified the policy, node mask and reported residency of both pages. The host exposed only that node. Cross-node placement and interleaving performance still need multi-node hardware. |

The API checks retained 325 Blood declarations and all 187 host signatures. The [15 new declarations](api-1.1.txt) and [one new package](manifests-1.1.txt) are recorded separately. Both compilers type-checked all 18 examples from 1.0.2 against the new packages and ran the prior atomic and async stress programs. Attempts to rewrite the additions after changing a 1.0 constant or adding a required capability failed.

Only this runtime repository was built. Physical network devices, capture hardware and production consumers were outside this run. A drain deadline keeps the queue available for retry. Calling the original blocking `close` with outstanding work can still wait indefinitely.

## 1.0.2

[Blood 0.0.24](releases/1.0.2/qualification-0.0.24.json) and [Blood 0.0.25](releases/1.0.2/qualification-0.0.25.json) passed `BRT_ROUNDS=10 make package` on Linux x86-64 under WSL2. Each passed 105 native tests at scheduler widths one and four and 105 in an optimized build with underflow guards at width four. The four-worker run exercises the concurrent cases. Blood 0.0.22 passed its 66-test legacy subset at both widths.

The 14 packages retained all 325 reviewed declarations, manifest requirements and 187 Linux host signatures. Both compilers built 18 ordinary examples and 19 static executables including the direct-entry line counter. The static executables passed the ELF and link map audits.

| Workload across 40 ordinary and static runs | Observed result |
| --- | --- |
| [Descriptor lifecycle](lifecycle.md) | 40,000 cycles. All 40 children reached the 64-descriptor limit, recovered and ended with the same four descriptors counted at startup. |
| [Atomic queues](atomic.md#stress-qualification) | 400,000 ordered values on each of the single-producer, multi-producer and shared-memory paths. |
| [io_uring cancellation](asyncio.md) | 1,280 accepted requests. 1,269 writes cancelled and 11 completed before cancellation took effect. |
| [Queue pressure](metrics.md) | 4,000,000 items accounted for with no live leases or queued items left. |
| [Relay](relay.md) and [reactor](scale.md) | 4,000,000 datagrams without drops or mismatches and 327,680 delivered readiness events. |

[Async failure checks](async-faults.md) cover allocation and mapping failures, rejected write and cancellation submissions and an unexpected completion during close. A separate [poll test](../tests/poll/main.blood) forces an interrupt before reporting readiness. A [signal test](../tests/interrupt/main.blood) checks the timeout on a real pipe. On Blood 0.0.25, deliberately skipping mapping cleanup or removing the retry caused the corresponding test to fail in a disposable build.

The packager rejected a missing report, invalid cancellation, lifecycle and queue results, changed source, a changed ordinary binary, a changed host object and a changed executable permission. Only the runtime workspace was tested for these patches. The [deployment limits](#scope-of-the-results) still apply. In particular a stuck file operation can delay close indefinitely.

## 1.0.1

The [metadata receiver](../packages/io/offload.blood) closes descriptor-bearing control messages before parsing datagram metadata. Regression checks cover repeated transfers, control truncation with 40 sent handles, reuse of the 28 descriptor slots available in the receive buffer and continued use of the sending handle. An independent check found the same descriptor count before and after repeated successful and truncated receives on both supported compilers.

The strict [file workload](../examples/asyncio/main.blood) now requires 32 accepted cancellation requests per run and an original completion for each one. Duplicate, unknown and completed request IDs must be rejected. A disposable build with cancellation disabled failed this check. A second negative trial changed the capability required by the metrics package and granted it to all internal callers. The manifest check still rejected the change.

[Blood 0.0.24](releases/1.0.1/qualification-0.0.24.json) and [Blood 0.0.25](releases/1.0.1/qualification-0.0.25.json) each passed 99 native tests at widths one and four, and 99 in an optimized build at width four with underflow guards. Blood 0.0.22 passed its 66-test legacy subset at both widths. Concurrency cases need four workers to exercise all participants.

Both supported compilers passed `BRT_ROUNDS=10 make package` on Linux x86-64. Across 40 ordinary and static runs the kernel accepted 1,280 cancellation requests, 1,270 writes were cancelled and 10 writes finished first. All 18 static executables passed their link checks. Packaging verifies the source, compiler, host object, executable hashes and strict workload results before creating archives.

## 1.0.0

The release was tested on Linux x86-64 under WSL2 with 4 KiB pages and Clang 21.1.8. The test workspace contained only this repository. No application source tree was changed or rebuilt for 1.0.0.

| Blood version | Native suite at width 1 | Native suite at width 4 | Build coverage | Results |
| --- | --- | --- | --- | --- |
| 0.0.25 | 98/98 | 98/98 | 14 packages, 17 ordinary programs and 18 static executables | [Qualification report](qualification-0.0.25.json) |
| 0.0.24 | 98/98 | 98/98 | Same build coverage | [Qualification report](qualification-0.0.24.json) |
| 0.0.22 | 65/65 | 65/65 | Eight-package legacy subset only | `make legacy` |

The counts are the native test runner's totals. Cases requiring concurrent participants return early at insufficient scheduler widths. The four-thread run exercises the two-producer and two-consumer queue and the shared mapping exchange. The recorder also runs at width five to exercise shutdown with all four input owners.

### Release run

Both compilers passed `BRT_ROUNDS=10 make qualify`. Each ran ten stress iterations on ordinary builds and ten on the static host. Across those 40 iterations, the release checks recorded the following totals.

| Workload | Verified result |
| --- | --- |
| [Bounded work queue](metrics.md) | 4,000,000 ordered messages. All checksums matched, every lease was returned and all queues drained. |
| [Local datagram relay](relay.md) | 4,000,000 datagrams across 250,000 pause and resume cycles. Zero drops, pending datagrams or sequence mismatches. |
| [Epoll](scale.md) | 327,680 notifications delivered from 1,024 eventfds per run. One-shot rearm, slot reuse and stale registration checks passed. |
| [Asynchronous files](asyncio.md) | 40 real io_uring runs on anonymous files. Each submitted 1,024 writes in groups of 32, checked data and IDs, requested cancellation, read past EOF and checked a bad descriptor. |

All four compiler and link combinations also passed IPv4 and IPv6 loopback for batch datagrams, UDP segmentation, receive coalescing options and nanosecond timestamps. Linux could deliver segments individually. A separate child with a 64-descriptor limit handled 60 eventfds in each build. CPU placement and restoration passed with one and two permitted CPUs. A synthetic 1,024-CPU topology exercised NUMA and physical-core preferences.

The [API check](compatibility.md) matched 325 compiler-visible declarations and 187 host signatures on each compiler. Negative trials in disposable copies rejected a changed constant and a renamed host wrapper. In both development and release builds, native Blood workers tested stable buffer addresses, deferred writes, cooperative cancellation and late completion. Eleven invalid memory consumers produced the expected compiler diagnostics.

The static link audit checked ELF headers, stack permissions, startup, dependency lists and linker inputs. Each compiler produced 17 hosted executables and one direct-entry program with no dynamic loader or shared libraries. Negative link trials rejected unknown libraries and input objects, duplicate host objects and a missing standard library archive. The ABI tests covered the timer calls, eight atomic loads and stores, syscall error handling, startup, thread teardown, signals, sockets and resolver behavior. The math regression checked 213,300 pairs of binary64 inputs against the system math reference for each compiler.

### Scope of the results

These are bounded local workloads. The release run did not exercise a physical NIC, capture hardware, DMA memory ordering, NUMA memory placement, a production deployment or an extended soak. The [microbenchmark](metrics.md) measures a specific allocation and reuse loop. Its timings depend on the compiler and local load. The [io_uring implementation](asyncio.md) relies on aligned x86-64 memory accesses and checked fence instructions. Repeat strict qualification on the intended deployment kernel and hardware.

## Earlier host tests using the three projects

These results come from the 0.1.0 host qualification. The 0.2.0 memory work exercised the supplied demo and external consumers. It did not migrate the three applications to the new package.

| Project | Reused material | Results with the new host |
| --- | --- | --- |
| BloodFlow 1.4.0 | The Linux host, direct entry, build and object checks, and offline acceptance cases | Blood 0.0.24 rebuilt all 18 programs, including 15 hosted and three direct-entry targets. All 18 maps passed. Bootstrap, ABI, offline behavior, scaling and acceptance passed. One, two and four workers produced identical CSV, JSONL and Parquet in the ordering tests. |
| BloodyiPerf 2.1.0 working tree | Slot budgeting for two endpoints, CPU masks, temporary pinning, padded counters and final publication | On 0.0.25 the static monitor matched a fresh ordinary monitor byte for byte for help, version, JSON schema and a saved resource report. |
| BloodyRewind 0.15.0 | Transfer and fallback behavior, file handoff, ring sizing, child cleanup and ownership requirements | On both 0.0.24 and 0.0.25 the archive, framer and insight programs linked and passed map checks. Insight matched the original on two sample captures. The insight, filter and worker suites passed with the original DVR, including recording, parallel reindex, corruption recovery and exact restore. |

[Consumer linker evidence](consumer-links.json) records hashes of the rebuilt applications and archive names. [Repeat the application checks](consumers.md) with local snapshots. The checks exercise the host directly in the applications. The higher-level packages were exercised in the supplied demos and tests. Migrating the applications to those APIs is a separate change.
