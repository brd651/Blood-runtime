# Linux release validation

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
