#!/usr/bin/env python3
"""Compare the compiler-visible package API and the Linux host exports."""
import argparse
import difflib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
BASELINE = ROOT / "docs/api-1.0.txt"


def blood(*args):
    cli = os.environ.get("BLOOD", "blood")
    output = subprocess.check_output([cli, *args, "--json"], cwd=ROOT, text=True, timeout=90)
    return json.loads(output)


def normalize(text):
    return " ".join(re.sub(r"//[^\n]*", "", text).split())


def snapshot():
    version = (ROOT / "VERSION").read_text().strip()
    manifests = sorted((ROOT / "packages").glob("*/package.blood"))
    expected = set()
    for path in manifests:
        manifest = path.read_text()
        if f'version: "{version}"' not in manifest:
            sys.exit(f"{path.relative_to(ROOT)} must use version {version}")
        expected.add(path.parent.relative_to(ROOT).as_posix())

    sigs = blood("map", "--sig", "--in", "packages", "--limit", "5000")["sigs"]
    if len(sigs) >= 5000 or {s["module"] for s in sigs} != expected:
        sys.exit("Incomplete Blood API index")
    # map exposes function effects, ownership, generics and derived impls.
    # Use show for enum variants, fields, constants and service bindings.
    declarations = [s["name"] for s in sigs if s["kind"] not in ("fn", "impl")]
    items = blood("show", *declarations)["items"]
    bodies = {s["name"]: s["text"].partition("\n")[2] for s in items}
    if set(bodies) != set(declarations) or not all(bodies.values()):
        sys.exit("Incomplete Blood declaration lookup")
    lines = [s["name"] + " | " + normalize(bodies.get(s["name"], s["sig"])) for s in sigs]
    host = []
    for path in sorted((ROOT / "host/host").glob("*.blood")):
        source = path.read_text()
        offset = len(host)
        for match in re.finditer(r"^pub fn abi_(\w+)\(([^)]*)\)\s*->\s*(\w+)", source, re.M):
            name, params, result = match.groups()
            host.append(f"host.{name} | ({normalize(params)}) -> {result}")
        if len(re.findall(r"^pub fn abi_", source, re.M)) != len(host) - offset:
            sys.exit(f"Unrecognized host declaration in {path.name}")
    if not host or len(set(lines + host)) != len(lines) + len(host):
        sys.exit("Missing or duplicate API entries")
    return sorted(lines + host), len(sigs), len(host)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="record an intentional, reviewed API change")
    args = parser.parse_args()
    lines, packages, host = snapshot()
    if args.write:
        BASELINE.write_text("\n".join(lines) + "\n")
    old = BASELINE.read_text().splitlines()
    if old != lines:
        print("\n".join(difflib.unified_diff(old, lines, fromfile=BASELINE.name,
                                             tofile="workspace API", lineterm="")))
        sys.exit("Public API changed. Review compatibility before updating the baseline.")
    print(f"PASS {packages} Blood API declarations and {host} Linux host exports")


if __name__ == "__main__":
    main()
