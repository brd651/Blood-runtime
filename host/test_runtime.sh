#!/usr/bin/env bash
set -euo pipefail
dir="$(cd "$(dirname "$0")" && pwd)"
tmp="$(mktemp -d "${TMPDIR:-/tmp}/blood-runtime-test.XXXXXXXX")"
trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/src"
cp "$dir/tests/clock.blood" "$tmp/src/main.blood"
sed "s/count/clock_test/g" "$dir/package.blood" > "$tmp/src/package.blood"
bash "$dir/build.sh" "$tmp/test" "$tmp/src" clock_test
"$tmp/test"
echo "runtime memory and clock tests passed"
