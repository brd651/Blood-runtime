# Validation of blood-runtime 0.3.0

The build used Linux x86-64 with 4096-byte pages, stock Blood compilers and Clang 21.1.8. All application trials ran in disposable copies. No deployment settings, application compiler pins or released binaries were replaced.

| Compiler | Native tests with one thread | Native tests with four threads | Build coverage |
| --- | --- | --- | --- |
| 0.0.25 | 66/66 | 66/66 | Nine packages, nine ordinary demos and ten static executables |
| 0.0.24 | 66/66 | 66/66 | Same as 0.0.25 |
| 0.0.22 | 62/62 | 62/62 | Eight packages via `make legacy`. Dedicated threads, the external memory harness and the host are excluded. |

## Regression checks

- **Batch datagrams** — [Six tests](../packages/io/mmsg_tests.blood) cover short sends, retry offsets, a 1,024-message drain, empty messages, truncation, buffer reuse, invalid requests, nonblocking errors, deadlines and cancellation. They also passed under Blood 0.0.25 release mode with overflow and underflow guards. Host conformance checks the raw timespec argument and two I/O vectors in a single datagram. The ordinary and static 0.0.25 [example](../examples/mmsg/main.blood) passed IPv4 and IPv6 loopback with two destinations and replies. The static example contains both exports and its link map lists only Blood objects, the Blood standard library and the host. No application checkout was modified or rebuilt for this change.

- **Memory** — [The new package](memory.md) has nine unit tests. An external consumer also checks that an unrelated completion key triggers the expected trap. At both scheduler widths, two workers release 2,000 buffers in total from a two-slot pool. Eleven invalid consumer programs fail with the required compiler diagnostics and a valid program passes. Development and release builds check 1,024 pairs of record and buffer addresses, pool reuse and real POSIX writes to anonymous files. The cancellation test accepts either confirmed cancellation or verified completion of the original write.
- **Capacity** — An inherited CPU mask with two allowed CPUs initially produced 62 runnable workers on the static host. The kernel filled just the active portion of the buffer. Clearing the remaining bytes restored a count of two. The suite exercises one CPU and two separated CPU IDs without an explicit thread override.
- **Overload** — A 12,000-push test checks item and byte limits and accounts for delivered and displaced entries. The pipeline demo sends 32 inputs in bursts, writes 16 and returns all 16 dropped leases. These checks bound charged bytes and live slots. They do not measure whole-process memory over a production shift.
- **Shutdown** — The recorder refuses fixed ownership when the planner cannot reserve its coordinator. At width five, a simulated deadline expires during a write. One payload is dropped, one queued item is cancelled, two writes finish, and a duplicate completion is rejected. The service ends with no active work. Separate tests use a simulated clock and real process and I/O timeouts.
- **Native adapters** — Tests cover short transfers, premature EOF, cancellation, SIGPIPE, descriptor passing, invalid ancillary messages, shared file access, affinity restoration, partial thread startup, child exit and escalation. A disposable supervisor receives USR1 and closes its watcher. A separate child is reaped after receiving its parent-death SIGTERM.
- **Static host** — Conformance and object checks cover 176 exported ABI functions, thread naming, thread-local storage, allocation, atomics, signals, clocks, files, address formatting, sockets and resolver behavior. Startup tests exercise overflow and reject an unknown trap. Negative link tests reject unrecognized libraries and map inputs, duplicate host objects and missing standard archives. The ten executable audits check ELF headers, dependencies, stack permissions and link inputs.

## Earlier host tests using the three projects

These results come from the 0.1.0 host qualification. The 0.2.0 memory work exercised the supplied demo and external consumers. It did not migrate the three applications to the new package.

| Project | Reused material | Results with the new host |
| --- | --- | --- |
| BloodFlow 1.4.0 | The Linux host, direct entry, build and object checks, and offline acceptance cases | Blood 0.0.24 rebuilt all 18 programs, including 15 hosted and three direct-entry targets. All 18 maps passed. Bootstrap, ABI, offline behavior, scaling and acceptance passed. One, two and four workers produced identical CSV, JSONL and Parquet in the ordering tests. |
| BloodyiPerf 2.1.0 working tree | Slot budgeting for two endpoints, CPU masks, temporary pinning, padded counters and final publication | On 0.0.25 the static monitor matched a fresh ordinary monitor byte for byte for help, version, JSON schema and a saved resource report. |
| BloodyRewind 0.15.0 | Transfer and fallback behavior, file handoff, ring sizing, child cleanup and ownership requirements | On both 0.0.24 and 0.0.25 the archive, framer and insight programs linked and passed map checks. Insight matched the original on two sample captures. The insight, filter and worker suites passed with the original DVR, including recording, parallel reindex, corruption recovery and exact restore. |

[Consumer linker evidence](consumer-links.json) records hashes of the rebuilt applications and archive names. [Repeat the application checks](consumers.md) with local snapshots. The checks exercise the host directly in the applications. The higher-level packages were exercised in the supplied demos and tests. Migrating the applications to those APIs is a separate change.

## Boundaries

The static host provides all 21 previously missing system and math names in the seven-program comparison, plus thread naming. The math test checks `ceil`, `floor`, `trunc` and `fmod` against local libm for 213,300 pairs of binary64 values. It compares every output bit except NaN sign and payload. Floating-point exception flags and alternative rounding environments remain outside the host contract. Export names alone cannot establish correctness for arbitrary applications.

Keep the existing native builds for the full iPerf benchmark, Rewind capture driver and DVR. The host does not supply `libcrypto`, `libatomic`, a general-purpose dynamic loader or full NSS. The mapping test uses two mappings of one regular file in one process. External device memory ordering and interprocess protocols need separate validation. No physical capture, live throughput benchmark, Windows port or production soak is claimed.
