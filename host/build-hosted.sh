#!/bin/bash
set -euo pipefail
dir="$(cd "$(dirname "$0")" && pwd)"
if (( $# < 1 || $# > 2 )); then echo 'usage: build-hosted.sh OUTPUT [ENTRY]' >&2; exit 2; fi
export BF_CC="${BLOOD_CC:-clang}" BF_WORK="${BRT_WORK:-$dir/../.work}"
export BF_TARGET="$(basename "${1:?output filename}")"
export BLOOD_CC="$dir/link-cc"
entry=()
if (( $# == 2 )); then
    [[ "$2" =~ ^[a-zA-Z_][a-zA-Z0-9_.]*$ ]] || exit 2
    entry=("$2")
fi
"${BLOOD:-blood}" build "${entry[@]}" --release -o "$1"
