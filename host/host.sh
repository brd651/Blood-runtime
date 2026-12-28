#!/bin/bash
# Build the Linux host in Blood with the stock compiler and its own ABI
# exports. Only project-owned bootstrap arithmetic traps are made immediate.
set -euo pipefail
dir="$(cd "$(dirname "$0")" && pwd)"
out="$(realpath -m "${1:?output object required}")"
mkdir -p "$(dirname "$out")"
cc="${BLOOD_CC:-clang}"
tmp="$(mktemp -d "${TMPDIR:-/tmp}/bfhost.XXXXXXXX")"
trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/src"
cp "$dir"/host/*.blood "$tmp/src/"
if [[ "${2:-}" == tests ]]; then
    for t in "$dir"/host/tests/*.blood; do cp "$t" "$tmp/src/test_$(basename "$t")"; done
fi
awk -v aliases="$tmp/aliases" -v list="$tmp/expected" -f "$dir/exports.awk" "$tmp"/src/*.blood > "$tmp/main.blood"
mv "$tmp/main.blood" "$tmp/src/main.blood"
(cd "$tmp/src"; "${BLOOD:-blood}" build --emit ir -o "$tmp/ir")
mapfile -t shards < <(grep -lE '^define .*@blood\$bfhost_bfhost\.|^define .*ccc .*@bf_' "$tmp"/ir/*shard*.ll)
test "${#shards[@]}" -gt 0
for f in "${shards[@]}"; do
    name="$(basename "$f")"
    "$cc" -O2 -ffunction-sections -fdata-sections -Wno-override-module -c "$f" -o "$tmp/$name.o"
done
bash "$dir/fatal-object.sh" "$tmp" "$tmp"/*.ll.o

ld -r "$tmp"/*.ll.o -o "$tmp/aggregate.o"
# Keep the compiler's private names private. Only names listed in our host
# manifest are permitted to cross the link boundary.
objcopy --redefine-sym bf_program=main --redefine-syms="$tmp/aliases" "$tmp/aggregate.o" "$tmp/exports.o"
objcopy --keep-global-symbols="$tmp/expected" "$tmp/exports.o"
nm --defined-only -g "$tmp/exports.o" | awk '$2=="T"{print $3}' | LC_ALL=C sort > "$tmp/actual"
LC_ALL=C sort "$tmp/expected" | diff -u - "$tmp/actual"
if nm -u "$tmp/exports.o" | grep -E '__blood_|__tls_get_addr'; then
    echo 'Host exports attempted to use the hosted runtime' >&2
    exit 1
fi
bash "$dir/low.sh" "$tmp/low.o"
bash "$dir/boundary.sh" "$tmp/boundary.o"
"$cc" -c "$dir/linux_abi.s" -o "$tmp/start.o"
"$cc" -c "$dir/start.s" -o "$tmp/entry.o"
ld -r -T "$dir/data.ld" "$tmp/entry.o" "$tmp/start.o" "$tmp/exports.o" "$tmp/low.o" "$tmp/boundary.o" -o "$tmp/host.o"
install -m 644 "$tmp/host.o" "$out"
