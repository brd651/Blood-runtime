#!/bin/bash
# Stock Blood exports implement raw memory access. Keep the project's six
# entry points and localize compiler-generated standard-library helpers.
set -euo pipefail
dir="$(cd "$(dirname "$0")" && pwd)"
out="$(realpath -m "${1:?output object required}")"
cc="${BLOOD_CC:-clang}"
tmp="$(mktemp -d "${TMPDIR:-/tmp}/bf-access.XXXXXXXX")"
trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/src"
cp "$dir"/access/*.blood "$tmp/src/"
(cd "$tmp/src"; "${BLOOD:-blood}" build --emit ir -o "$tmp/ir")
mapfile -t shards < <(grep -lE '^define .*@bf_(byte|put|store_u8|load_u8|load|store)\(' "$tmp"/ir/*shard*.ll)
test "${#shards[@]}" -gt 0
for f in "${shards[@]}"; do
    "$cc" -Wno-override-module -O2 -ffunction-sections -fdata-sections -c "$f" -o "$tmp/$(basename "$f").o"
done
ld -r "$tmp"/*.o -o "$tmp/access.o"
objcopy --keep-global-symbol=bf_load --keep-global-symbol=bf_store --keep-global-symbol=bf_byte --keep-global-symbol=bf_put \
    --keep-global-symbol=bf_load_u8 --keep-global-symbol=bf_store_u8 "$tmp/access.o"
"$cc" -c "$dir/syscall.s" -o "$tmp/syscall.o"
ld -r "$tmp/access.o" "$tmp/syscall.o" -o "$tmp/low.o"
if [[ -n "$(nm -u "$tmp/low.o")" ]]; then
    echo 'Unexpected dependencies in low-level Blood helpers' >&2
    nm -u "$tmp/low.o" >&2
    exit 1
fi
install -m 644 "$tmp/low.o" "$out"
