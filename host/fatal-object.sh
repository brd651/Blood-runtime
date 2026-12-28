#!/bin/bash
# Bind only the adapter's unhandled failures to the early, TLS-free UD2.
# Application objects retain the normal Blood runtime diagnostics.
set -euo pipefail
tmp="${1:?build directory required}"
shift
(( $# > 0 ))
: > "$tmp/metadata-symbols"
for obj in "$@"; do
    nm --undefined-only --format=posix "$obj" > "$tmp/undefined"
    while read -r symbol _; do
        case "$symbol" in
            __blood_trap_assertion_failed|__blood_trap_integer_overflow|\
            __blood_trap_division_by_zero|__blood_trap_shift_out_of_bounds|\
            __blood_trap_bounds|__blood_trap_bounds_check|\
            __blood_trap_requires_violation|__blood_trap_ensures_violation)
                objcopy --redefine-sym "$symbol=bf_local_fatal" "$obj" ;;
            __blood_trap_*)
                echo "Unrecognized bootstrap dependency: $symbol" >&2
                exit 1 ;;
            .fn_*) printf '%s\n' "$symbol" >> "$tmp/metadata-symbols" ;;
        esac
    done < "$tmp/undefined"
done
if [[ ! -s "$tmp/metadata-symbols" ]]; then exit 0; fi
# The compiler's site records reference name strings from its entry unit.
# Keep the read-only data and only the names used by this set of objects.
# Pulling in the entry unit itself would introduce a second main and TLS.
"${BLOOD_CC:-clang}" -Wno-override-module -c -O2 "$tmp"/ir/*-entry.ll -o "$tmp/ir/constants.o"
LC_ALL=C sort -u -o "$tmp/metadata-symbols" "$tmp/metadata-symbols"
objcopy -j .blood_blame --strip-all --keep-symbols="$tmp/metadata-symbols" \
    "$tmp/ir/constants.o" "$tmp/metadata.ll.o"
