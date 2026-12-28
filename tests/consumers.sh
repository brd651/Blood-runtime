#!/usr/bin/env bash
# Optional Linux integration tests using clean application snapshots.
set -euo pipefail
if (( $# != 5 )); then
    echo "usage: consumers.sh REWIND_ROOT REWIND_DVR IPERF_ROOT MONITOR REPORT_DIR" >&2
    exit 2
fi
rewind=$(realpath "$1")
dvr=$(realpath "$2")
iperf=$(realpath "$3")
monitor=$(realpath "$4")
report=$(realpath "$5")
root=$(cd "$(dirname "$0")/.." && pwd)
for f in "$dvr" "$monitor"; do test -x "$f"; done
test -f "$report/summary.csv"
BLOOD_TOOLCHAIN=$(python3 "$root/tests/toolchain.py")
export BLOOD_TOOLCHAIN
scratch=$(mktemp -d "${TMPDIR:-/tmp}/blood-runtime-clients.XXXXXXXX")
trap 'rm -rf -- "$scratch"' EXIT
export BLOOD_OFFLINE=1 BLOOD="${BLOOD:-blood}" BRT_WORK="$scratch/host"
mkdir -p "$BRT_WORK" "$scratch/bin"
bash "$root/host/host.sh" "$BRT_WORK/bfhost.o"
for name in archive framer insight; do
    mkdir "$scratch/$name"
    cp "$rewind/$name/"*.blood "$scratch/$name/"
    (cd "$scratch/$name"; bash "$root/host/build-hosted.sh" "$scratch/bin/br-$name")
done
cp "$dvr" "$scratch/bin/br-dvr"
cp -a "$rewind/samples" "$rewind/tests" "$scratch/"
for name in insight filters workers; do
    (cd "$scratch"; timeout 75 sh "tests/$name.sh")
done
for name in case-03.pcap case-04.pcap; do
    "$scratch/bin/br-insight" "$scratch/samples/$name" >"$scratch/got"
    # The original insight executable must be present for parity.
    "$rewind/bin/br-insight" "$scratch/samples/$name" >"$scratch/expected"
    cmp "$scratch/got" "$scratch/expected"
done
mkdir "$scratch/bench"
cp "$iperf/bench/"*.blood "$scratch/bench/"
(cd "$scratch/bench"; bash "$root/host/build-hosted.sh" "$scratch/bin/monitor")
for arg in --help --version --json-schema --report; do
    args=("$arg")
    if [[ "$arg" == --report ]]; then args+=("$report"); fi
    "$scratch/bin/monitor" "${args[@]}" >"$scratch/got"
    "$monitor" "${args[@]}" >"$scratch/expected"
    cmp "$scratch/got" "$scratch/expected"
done
echo 'PASS Linux consumer builds, Rewind tests and monitor parity'
python3 "$root/tests/audit_link.py" --work "$BRT_WORK" --hosted \
    "$scratch/bin/br-archive" "$scratch/bin/br-framer" "$scratch/bin/br-insight" "$scratch/bin/monitor"
