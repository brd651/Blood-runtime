#!/bin/bash
set -euo pipefail
dir="$(cd "$(dirname "$0")" && pwd)"
tmp="$(mktemp -d "${TMPDIR:-/tmp}/bfhost-test.XXXXXXXX")"
trap 'rm -rf "$tmp"' EXIT
bash "$dir/host.sh" "$tmp/bfhost.o" tests
"${BLOOD_CC:-clang}" -fuse-ld=bfd -static -nostdlib -Wl,--gc-sections,-z,noexecstack \
    -Wl,--defsym=main=bf_testmain "$tmp/bfhost.o" -o "$tmp/test"
rc=0
"$tmp/test" || rc=$?
if ((rc)); then echo "Host ABI conformance failed at check $rc" >&2; exit "$rc"; fi
echo "PASS Blood startup, aligned and unaligned memory, atomic updates across four workers, allocator, signal actions, descriptors, sendmmsg/recvmmsg, epoll and timerfd, thread isolation, destructors, IPv4/IPv6, localhost and DNS packets"
