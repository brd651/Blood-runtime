#!/bin/bash
# Atomic<T> is passed by reference inside Blood, but is deliberately not
# a by-value C object. Bind the private methods to the platform ABI.
# The compiler generates every operation including its memory ordering.
set -euo pipefail
dir="$(cd "$(dirname "$0")" && pwd)"
out="$(realpath -m "${1:?boundary object required}")"
cc="${BLOOD_CC:-clang}"
tmp="$(mktemp -d "${TMPDIR:-/tmp}/bf-cells.XXXXXXXX")"
trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/src"
cp "$dir"/boundary/*.blood "$tmp/src/"
(cd "$tmp/src"; "${BLOOD:-blood}" build --emit ir -o "$tmp/ir")
mapfile -t shards < <(grep -lE '^define .*@blood\$boundary_boundary\.bf_' "$tmp"/ir/*shard*.ll)
test "${#shards[@]}" -gt 0
# Refuse codegen changes such as a by-value copy, different cell width,
# extra parameter or loss of atomic ordering before adapting any symbol.
require_ir() {
    if [[ $(grep -hE "$1" "${shards[@]}" | wc -l) != 1 ]]; then
        echo "Unexpected Blood cell ABI or lowering: $1" >&2
        exit 1
    fi
}
for op in cas release acquire tid hook destroy invoke load1 load2 load4 load8 store1 store2 store4 store8; do
    case "$op" in
        cas) args='ptr nonnull align 8 dereferenceable\(8\) %arg_0, i64 noundef %arg_1, i64 noundef %arg_2';;
        release) args='ptr nonnull align 8 dereferenceable\(8\) %arg_0, i64 noundef %arg_1';;
        acquire) args='ptr nonnull align 8 dereferenceable\(8\) %arg_0';;
        tid) args='ptr nonnull align 4 dereferenceable\(4\) %arg_0';;
        load*) width=${op#load}; bits=$((width*8)); args="ptr nonnull align $width dereferenceable\\($width\\) %arg_0, i64 noundef %arg_1";;
        store*) width=${op#store}; args="ptr nonnull align $width dereferenceable\\($width\\) %arg_0, i64 noundef %arg_1, i64 noundef %arg_2";;
        hook) args='i64 noundef %arg_0';;
        *) args='i64 noundef %arg_0, i64 noundef %arg_1';;
    esac
    require_ir '^define (internal|hidden) fastcc noundef i64 @blood\$boundary_boundary\.bf_'"$op"'\$[0-9a-f]+\('"$args"'\)'
done
require_ir 'cmpxchg ptr %arg_0, i64 .* seq_cst seq_cst, align 8'
grep -hqE 'load atomic i64, ptr %arg_0 acquire, align 8' "${shards[@]}"
grep -hqE 'load atomic i32, ptr %arg_0 acquire, align 4' "${shards[@]}"
grep -hqE 'store atomic i64 .*ptr %arg_0 release, align 8' "${shards[@]}"
for width in 1 2 4 8; do
    bits=$((width*8))
    for order in monotonic acquire seq_cst; do
        grep -hqE "load atomic i$bits, ptr %arg_0 $order, align $width" "${shards[@]}"
    done
    for order in monotonic release seq_cst; do
        grep -hqE "store atomic i$bits .*ptr %arg_0 $order, align $width" "${shards[@]}"
    done
done
for f in "${shards[@]}"; do
    unit="$tmp/$(basename "$f")"
    sed -E -e '/@blood\$boundary_boundary\.bf_/ {
        s/define internal fastcc/define hidden ccc/
        s/fastcc/ccc/g
        s/@blood\$boundary_boundary\.(bf_[a-z0-9]+)\$[a-f0-9]+/@\1/g
    }' "$f" > "$unit"
    "$cc" -c "$unit" -O2 -ffunction-sections -fdata-sections -Wno-override-module -o "$unit.o"
done
bash "$dir/fatal-object.sh" "$tmp" "$tmp"/*.ll.o

ld -r --gc-sections -u bf_cas -u bf_acquire -u bf_release -u bf_tid -u bf_invoke -u bf_hook -u bf_destroy $(printf -- "-u bf_load%s -u bf_store%s " 1 1 2 2 4 4 8 8) "$tmp"/*.o -o "$tmp/boundary.o"
objcopy -w --localize-symbol=".fn_*" --strip-symbol=bf_pick "$tmp/boundary.o"
if nm -u "$tmp/boundary.o" | grep -Ev ' U bf_local_fatal$'; then
    nm -u "$tmp/boundary.o" >&2
    exit 1
fi
install -m 644 "$tmp/boundary.o" "$out"
