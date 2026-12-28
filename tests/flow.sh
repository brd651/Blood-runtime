#!/usr/bin/env bash
# Rebuild a trusted BloodFlow 1.4.0 checkout without changing its runtime.
set -euo pipefail
if (( $# < 1 || $# > 2 )); then
    echo "usage: flow.sh FLOW_ROOT [LINK_REPORT]" >&2
    exit 2
fi
root=$(cd "$(dirname "$0")/.." && pwd)
flow=$(realpath "$1")
report=()
if (( $# == 2 )); then report=(--report "$(realpath -m "$2")"); fi
test -f "$flow/tests/test_dependencies.py"
test -f "$flow/package.lock"
export BLOOD_OFFLINE=1 BLOOD="${BLOOD:-blood}" BLOOD_CC="${BLOOD_CC:-clang}"
BLOOD_TOOLCHAIN=$(python3 "$root/tests/toolchain.py")
export BLOOD_TOOLCHAIN
scratch=$(mktemp -d "${TMPDIR:-/tmp}/blood-runtime-flow.XXXXXXXX")
trap 'rm -rf -- "$scratch"' EXIT
export BRT_WORK="$scratch/.work"
tar -C "$flow" --exclude='./runtime' --exclude='./.git' --exclude='./.tools' \
    --exclude='.blood' --exclude='.work' -cf - . | tar -C "$scratch" -xf -
cp -a "$root/host" "$scratch/runtime"
cd "$scratch"
make -B -j"${FLOW_JOBS:-2}" build
python3 tests/test_dependencies.py --maps "${report[@]}"
for test in test_bootstrap test_host_abi test_host_paths test_scaling acceptance; do
    python3 "tests/$test.py"
done
