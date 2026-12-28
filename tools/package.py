#!/usr/bin/env python3
"""Package a tested source tree and the corresponding Linux binaries."""
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from verify import DEMOS, environment
from audit_link import audit, require


def inputs():
    names = ["Makefile", "workspace.blood", ".gitignore", "VERSION", "README.md"]
    for folder in ("host", "packages", "tests", "docs", "notices", "examples", "tools"):
        for path in (ROOT / folder).rglob("*"):
            name = path.relative_to(ROOT)
            if any(p in (".blood", ".work", "__pycache__") for p in name.parts):
                continue
            if path.is_file() and path.suffix not in (".pyc", ".o", ".map"):
                require(not path.is_symlink(), f"Unexpected symlink {name}")
                names.append(name.as_posix())
    return {name: ((ROOT / name).read_bytes(), 0o755 if (ROOT / name).stat().st_mode & 0o111
                   else 0o644) for name in sorted(names)}


def checksum_files(files):
    sums = "".join(f"{hashlib.sha256(data).hexdigest()}  {name}\n"
                   for name, (data, _) in sorted(files.items()))
    return dict(files, SHA256SUMS=(sums.encode(), 0o644))


def write_source(target, prefix, files):
    with zipfile.ZipFile(target, "w") as out:
        for name, (data, mode) in checksum_files(files).items():
            info = zipfile.ZipInfo(prefix + "/" + name)
            info.create_system = 3
            info.external_attr = (0o100000 | mode) << 16
            out.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)


def write_kit(target, prefix, files):
    with target.open("wb") as f, gzip.GzipFile(filename="", mode="wb", fileobj=f, mtime=0) as gz:
        with tarfile.open(fileobj=gz, mode="w") as out:
            for name, (data, mode) in checksum_files(files).items():
                info = tarfile.TarInfo(prefix + "/" + name)
                info.mode = mode
                info.size = len(data)
                out.addfile(info, io.BytesIO(data))


def main():
    blood, work, compiler = environment()
    version = (ROOT / "VERSION").read_text().strip()
    prefix = "blood-runtime-" + version
    dist = Path(os.environ.get("BRT_DIST", ROOT / ".work" / "dist")).resolve()
    dist.mkdir(exist_ok=True, parents=True)
    directory = work / "static"
    link_info = audit(work, [directory / "flowcount"], [directory / name for name in DEMOS])
    require(link_info == json.loads((work / "links.json").read_text()), "Re-run make verify")
    files = inputs()
    source = dist / (prefix + "-source.zip")
    memory = dist / (prefix + "-memory.zip")
    kit = dist / (prefix + "-linux-x86_64.tar.gz")
    write_source(source, prefix, files)
    # Preserve the same local paths so the small workspace runs unmodified.
    subset = {name: entry for name, entry in files.items()
              if name in (".gitignore", "workspace.blood", "tests/memory_rejections.py")
              or name.startswith(("packages/memory/", "examples/memory/", "tests/memory_native/"))}
    guide, mode = files["docs/memory.md"]
    subset["README.md"] = (guide.replace(b"](../", b"]("), mode)
    write_source(memory, prefix + "-memory", subset)
    for name in link_info:
        files["prebuilt/bin/" + name] = ((directory / name).read_bytes(), 0o755)
    for name in ("bfhost.o", "links.json"):
        files["prebuilt/" + name] = ((work / name).read_bytes(), 0o644)
    build = {"runtime": version, "target": "linux-x86_64", "blood": compiler,
             "compiler": subprocess.check_output([blood, "--version"], text=True).strip(),
             "clang": subprocess.check_output([os.environ["BLOOD_CC"], "--version"],
                                              text=True).splitlines()[0]}
    files["prebuilt/build.json"] = ((json.dumps(build, indent=2) + "\n").encode(), 0o644)
    write_kit(kit, prefix, files)
    sums = "".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n" for p in [source, memory, kit])
    (dist / (prefix + "-SHA256SUMS")).write_text(sums)
    print(sums, end="")


if __name__ == "__main__":
    main()
