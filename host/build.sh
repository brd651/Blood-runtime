#!/usr/bin/env bash
# Link a Blood main with only the Linux entry and syscall ABI.
set -euo pipefail
dir="$(cd "$(dirname "$0")" && pwd)"
out="$(realpath -m "${1:?usage: build.sh OUTPUT [SOURCE_DIR NAMESPACE]}")"
src="$(realpath "${2:-$dir}")"
ns="${3:-count}"
[[ "$ns" =~ ^[a-zA-Z_][a-zA-Z0-9_]*$ ]] || exit 2
export BLOOD_CC="${BLOOD_CC:-clang}"
export BLOOD_OFFLINE=1
tmp="$(mktemp -d "${TMPDIR:-/tmp}/blood-runtime.XXXXXXXX")"
trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/src"
if [[ "$src" == "$dir" ]]; then
    cp "$dir/count.blood" "$tmp/src/"
    cp "$dir/linux_rt.blood" "$tmp/src/"
    cp "$dir/package.blood" "$tmp/src/"
else
    cp "$src"/*.blood "$tmp/src/"
fi
if [[ "$src" != "$dir" ]]; then cp "$dir/linux_rt.blood" "$tmp/src/"; fi
(cd "$tmp/src" && "${BLOOD:-blood}" build --emit ir -o "$tmp/ir")
# The compiler emits the System V entry from an ordinary Blood @c_fn.
test "$(grep -hE '^define .*ccc .*i8 @bf_entry\(i64 ' "$tmp"/ir/*shard*.ll | wc -l)" = 1
# Project functions may be emitted in several IR shards. Keep the set
# reachable from the entry point and let the linker reject unresolved ABI calls.
mapfile -t shards < <(grep -lE '^define [^@]*@blood\$[^ (]*('"$ns"'|linux_rt)\.' "$tmp"/ir/*shard*.ll)
for unit in "${shards[@]}"; do
    "$BLOOD_CC" -Wno-override-module -O2 -ffunction-sections -fdata-sections -c "$unit" -o "$tmp/$(basename "$unit").o"
done
bash "$dir/fatal-object.sh" "$tmp" "$tmp"/*.ll.o

bash "$dir/low.sh" "$tmp/low.o"
"$BLOOD_CC" -c "$dir/start.s" -o "$tmp/start.o"
work="${BRT_WORK:-$dir/../.work}"
mkdir -p "$work/linkmaps"
"$BLOOD_CC" -fuse-ld=bfd -nostdlib -static -Wl,-Map="$work/linkmaps/$(basename "$out").map" -Wl,--gc-sections,-z,noexecstack -o "$tmp/program" "$tmp"/*.o
if readelf -l -d "$tmp/program" | grep -E 'INTERP|NEEDED'; then
    echo 'Unexpected dynamic dependency in freestanding executable' >&2
    exit 1
fi
install -m 755 "$tmp/program" "$out"
