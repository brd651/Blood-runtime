# Linux x86-64 host

The full host provides startup, allocation, thread-local storage, threads, system calls and selected libc ABI functions for Blood's standard library. It uses fixed-address Linux x86-64 executables with 4 KiB pages and static TLS. It retains Blood's scheduler. The minimal entry path builds programs without the hosted standard library startup.

## Build

Install the Blood release pinned in [workspace.blood](../workspace.blood), Clang 21, GNU binutils, Bash and awk. Set BLOOD and BLOOD_CC to absolute compiler paths. The host source requires local FFI permissions. Build in a writable directory.

~~~sh
export BRT_WORK="$PWD/.runtime-work"
mkdir -p "$BRT_WORK"
bash /path/to/blood-runtime-ext/host/host.sh "$BRT_WORK/bfhost.o"
cd /path/to/application
bash /path/to/blood-runtime-ext/host/build-hosted.sh "$PWD/app-static"
~~~

The wrapper builds the application in its current directory and writes its linker map to BRT_WORK/linkmaps using the output basename. BRT_WORK defaults to .work beside the host directory. Use distinct work directories for concurrent builds or identical output basenames. The wrapper rejects unexpected -l libraries. The audited link uses neither libcrypto nor libatomic. The build uses stock compiler output with checked adaptations to fifteen functions. Compiler upgrades require reviewing the emitted code.

For the minimal path, run host/build.sh with an output filename and optionally a source directory and namespace. The default builds the included line counter. The source directory must include a package manifest and main function. See host/test_runtime.sh and host/test.py for examples.

## Test

~~~sh
bash /path/to/blood-runtime-ext/host/test-host.sh
bash /path/to/blood-runtime-ext/host/test_runtime.sh
~~~

Host conformance covers startup, allocation, atomics, thread isolation, destructors, signals, descriptors, networking and DNS. Additional tests cover address formatting, affinity failure and current-thread naming. Link maps and executable checks should also run for each consumer.

## Atomic loads and stores

The host implements the eight Linux ABI symbols for atomic loads and stores at widths 1, 2, 4 and 8 bytes. Blood generates the operations and their memory orderings. The build checks the generated signatures and instructions before adapting the calling convention. Sequentially consistent stores use exchange. The caller must supply a valid, naturally aligned address in ordinary memory. The interface is a subset of the compiler atomic ABI. See [the queue guide](atomic.md) for the higher-level API.

## Linux batch socket calls

The static host exports `sendmmsg(fd, messages, count, flags)` and `recvmmsg(fd, messages, count, flags, timeout)`. The [Blood wrappers](../host/host/linux_extra.blood) call Linux x86-64 system calls 307 and 299 through the same entry point as `sendmsg` and `recvmsg`. The host preserves short positive counts and maps negative kernel results to -1 and thread-local errno.

Direct ABI callers supply a writable array of 64-byte Linux x86-64 `mmsghdr` records. Each contains a 56-byte `msghdr`, a 32-bit result length and four padding bytes. Callers own all nested I/O vectors, addresses and ancillary data. Keep them valid through the call and restore input capacities before reuse. A non-null timeout points to a writable Linux timespec with 64-bit seconds and nanoseconds. For a bounded wait use [recvmmsg_until](io.md#batch-datagrams).

The conformance test sends one datagram split across two vectors, exercises the timeout argument with valid and invalid values, and checks nonblocking errno. The static example's link audit also checks both exported symbols.

## Limits

This host implements the subset of the Linux and libc ABI required by supported applications. Dynamic loading is unavailable. DNS supports a limited resolver and does not implement full NSS. Thread-specific keys are bounded to 256. pthread_setname_np supports the calling thread and returns ENOTSUP for another thread. inet_ntop handles IPv4 and compressed IPv6. IPv4-mapped and IPv4-compatible IPv6 addresses use dotted decimal. Invalid families return EAFNOSUPPORT and short buffers return ENOSPC without changing the destination. External ABI callers must supply valid pointers and Linux x86-64 structures. Host functions translate kernel errors to errno where the libc interface requires it. The minimal syscall path returns negative kernel errors directly.

Hardware memory and device atomics require their own aligned access and ordering tests. Qualify each driver independently before changing its atomic implementation. The host is experimental for additional programs. Test startup, output parity and failure behavior on each target before adopting it.

The bootstrap regression test requires an existing host object at BRT_WORK/bfhost.o.

~~~sh
python3 /path/to/blood-runtime-ext/host/tests/test_bootstrap.py
~~~

The minimal build also writes its map under BRT_WORK/linkmaps. Its default is the same as the hosted build. The bootstrap test checks early startup, overflow termination, rejection of unknown trap dependencies and the layout of the host's zero-initialized storage.

Run `python3 host/tests/test_host_abi.py` from the package root after building the host object. This checks the export list, unresolved dependencies, assembly inputs and generated atomic instructions. The host conformance tests also exercise mapped IPv6, invalid address families, short buffers, thread name limits and signal restoration.

## Using a workspace or the prebuilt kit

The command `host/build-hosted.sh OUTPUT [ENTRY]` accepts an explicit entry such as `runtime_demo.main` when the workspace contains several programs. Use a new directory for the host object and linker maps. The Linux kit contains the tested object in `prebuilt/bfhost.o`. Match its compiler in `prebuilt/build.json` or rebuild the object locally. From the extracted kit root, the following builds and audits the batch example.

~~~sh
export BRT_WORK="$PWD/.work/consumer"
mkdir -p "$BRT_WORK"
cp prebuilt/bfhost.o "$BRT_WORK/"
bash host/build-hosted.sh "$BRT_WORK/service" runtime_demo.main
python3 tests/audit_link.py --work "$BRT_WORK" --hosted "$BRT_WORK/service" \
    --report "$BRT_WORK/report.json"
~~~

For direct entry, pass `--minimal` followed by the executable paths. The audit checks ELF architecture, entry point and symbols, stack permissions, dynamic dependencies and GNU map input names. Hosted links require one standard library archive and one host object. The compiler driver allows the exact Clang version and target probe used when selecting the official bundled archive. A different compiler build can require a new, reviewed link rule. The map audit is a build regression check. It assumes trusted compiler inputs.

## Math entries

The wrapper generator treats `ceil`, `floor`, `trunc` and `fmod` as a separate double-precision calling convention. All other host wrappers use the existing integer and pointer convention. The math routines work on binary64 significands, including subnormal values and signed zero. Remainder with a zero divisor or infinite dividend reports a domain error and returns NaN for non-NaN operands. This subset does not implement the floating-point exception environment.

`tests/test_math.py` uses a disposable copy of the host object with four renamed symbols. The names prevent compiler folding into built-in math operations. A Blood caller passes the same bit patterns to those exports that Python passes to local libm. The reference library is a test dependency only.
