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

from toolchain import select_compiler

ROOT = Path(__file__).resolve().parents[1]


def baselines(kind, minor):
    return [ROOT / f"docs/{kind}-2.{i}.txt" for i in range(minor + 1)]


class ManifestParser:
    """Parse the restricted package manifest grammar used by runtime libraries."""
    token = re.compile(r'\s+|//[^\n]*|"(?:[^"\\]|\\.)*"|[A-Za-z_][A-Za-z_0-9]*|[{}\[\]():.,]')

    def __init__(self, source):
        self.tokens = []
        pos = 0
        while pos < len(source):
            match = self.token.match(source, pos)
            if not match:
                raise ValueError(f"Unsupported manifest syntax near {source[pos:pos+30]!r}")
            t = match.group()
            if not t.isspace() and not t.startswith("//"):
                self.tokens.append(t)
            pos = match.end()
        self.i = 0

    def take(self, expected=None):
        if self.i == len(self.tokens):
            raise ValueError("Unexpected end of manifest")
        t = self.tokens[self.i]
        self.i += 1
        if expected is not None and t != expected:
            raise ValueError(f"Expected {expected}, got {t}")
        return t

    def peek(self):
        return self.tokens[self.i] if self.i < len(self.tokens) else None

    def value(self):
        t = self.take()
        if t == "[":
            values = []
            while self.peek() != "]":
                values.append(self.value())
                if self.peek() != "]":
                    self.take(",")
            self.take("]")
            return values
        if t.startswith('"'):
            return json.loads(t)
        if t == ".":
            name = self.take()
            return {"variant": name, "fields": self.object() if self.peek() == "{" else {}}
        if t in ("Dep", "Ffi", "Package"):
            return {"type": t, "fields": self.object()}
        if t in ("true", "false"):
            return t == "true"
        raise ValueError(f"Unsupported manifest value {t}")

    def object(self):
        self.take("{")
        fields = {}
        while self.peek() != "}":
            key = self.take()
            if key in fields or not re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*", key):
                raise ValueError(f"Invalid or duplicate field {key}")
            self.take(":")
            fields[key] = self.value()
            if self.peek() == ",":
                self.take(",")
        self.take("}")
        return fields

    def parse(self):
        result = self.value()
        if self.peek() is not None or not isinstance(result, dict) or result.get("type") != "Package":
            raise ValueError("Expected a single Package manifest")
        return result["fields"]


def manifest_line(source, version):
    fields = ManifestParser(source).parse()
    unknown = set(fields) - {"name", "version", "caps", "test_caps", "ffi", "deps", "entry"}
    if unknown:
        raise ValueError(f"Unsupported package fields {sorted(unknown)}")
    if fields.get("version") != version:
        raise ValueError("Package version does not match runtime")
    if not isinstance(fields.get("name"), str) or not isinstance(fields.get("deps", []), list):
        raise ValueError("Invalid name or dependency list")

    def caps(values):
        if not isinstance(values, list) or any(
            not isinstance(v, dict) or set(v) != {"variant", "fields"} or v["fields"]
            for v in values
        ):
            raise ValueError("Unsupported capability declaration")
        return sorted(v["variant"] for v in values)
    ffi = fields.get("ffi", {"type": "Ffi", "fields": {}})
    if not isinstance(ffi, dict) or ffi.get("type") != "Ffi" or set(ffi["fields"]) - {"symbols"}:
        raise ValueError("Unsupported FFI requirements")
    symbols = ffi["fields"].get("symbols", [])
    if not isinstance(symbols, list) or any(not isinstance(s, str) for s in symbols):
        raise ValueError("Invalid FFI symbols")
    deps = []
    for dep in fields.get("deps", []):
        if not isinstance(dep, dict) or dep.get("type") != "Dep":
            raise ValueError("Unsupported dependency")
        d = dict(dep["fields"])
        if set(d) - {"name", "source", "allow_ffi", "caps"}:
            raise ValueError("Unsupported dependency fields")
        source = d.get("source")
        if source == {"variant": "Blood", "fields": {}}:
            if not isinstance(d.get("name"), str) or "allow_ffi" in d:
                raise ValueError("Expected a named official package without FFI grants")
            deps.append({"name": d["name"], "source": "Blood", "caps": caps(d.get("caps", []))})
            continue
        if not isinstance(source, dict) or source.get("variant") != "Path" or set(source["fields"]) != {"path"}:
            raise ValueError("Expected a local path or official Blood dependency")
        if (not isinstance(d.get("name"), str) or not isinstance(source["fields"]["path"], str)
                or not isinstance(d.get("allow_ffi", False), bool)):
            raise ValueError("Invalid dependency requirements")
        deps.append({"name": d["name"], "path": source["fields"]["path"],
                     "allow_ffi": d.get("allow_ffi", False), "caps": caps(d.get("caps", []))})
    return {"name": fields["name"], "caps": caps(fields.get("caps", [])),
            "ffi": sorted(symbols), "deps": sorted(deps, key=lambda d: d["name"]),
            "entry": fields.get("entry")}


def manifest_snapshot(root=ROOT):
    version = (root / "VERSION").read_text().strip()
    lines = []
    for path in sorted((root / "packages").glob("*/package.blood")):
        try:
            line = manifest_line(path.read_text(), version)
        except (ValueError, KeyError, TypeError) as e:
            raise ValueError(f"{path}: {e}") from e
        lines.append(path.parent.name + " | " + json.dumps(line, sort_keys=True, separators=(",", ":")))
    if not lines:
        raise ValueError("No runtime package manifests")
    return sorted(lines)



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
        manifest_line(path.read_text(), version)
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


def additions(current, original, name):
    """Minor releases preserve all declarations and package permissions."""
    lost = sorted(set(original) - set(current))
    if lost:
        raise ValueError(f"Removed or changed entries in {name}\n" + "\n".join(lost))
    return sorted(set(current) - set(original))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="record reviewed additions for this minor only")
    args = parser.parse_args()
    select_compiler()
    version = (ROOT / "VERSION").read_text().strip()
    if not re.fullmatch(r"2\.[0-9]+\.[0-9]+", version):
        sys.exit("Expected a 2.x.y runtime extension version")
    minor = int(version.split(".")[1])
    manifests = manifest_snapshot()
    lines, packages, host = snapshot()
    updates = {}
    for kind, current in (("manifests", manifests), ("api", lines)):
        *earlier, path = baselines(kind, minor)
        original = [line for file in earlier for line in file.read_text().splitlines()]
        if len(original) != len(set(original)):
            sys.exit(f"Duplicate definitions in earlier {kind} snapshots")
        updates[path] = additions(current, original, kind)
    for path, expected in updates.items():
        if args.write:
            path.write_text("".join(line + "\n" for line in expected))
        old = path.read_text().splitlines()
        if old != expected:
            print("\n".join(difflib.unified_diff(old, expected, fromfile=path.name,
                                                 tofile="workspace additions", lineterm="")))
            sys.exit("Review these additions before changing their baseline.")
    print(f"PASS {packages} Blood API declarations, {host} Linux host exports and package requirements")
    print(f"PASS checked version 2 contracts and {len(manifests)} library manifests")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, TypeError, OSError) as exc:
        sys.exit(f"Invalid API manifest or baseline: {exc}")
