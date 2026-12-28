#!/usr/bin/env python3
"""Package a tested source tree and the corresponding Linux binaries."""
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import sys
import tarfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from verify import DEMOS, environment
from audit_link import audit, require
from release import inputs, inventory, read_record, check_report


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
    _, work, compiler = environment()
    version = (ROOT / "VERSION").read_text().strip()
    prefix = "blood-runtime-ext-" + version
    dist = Path(os.environ.get("BRT_DIST", ROOT / ".work" / "dist")).resolve()
    directory = work / "static"
    link_info = audit(work, [directory / "flowcount"], [directory / name for name in DEMOS])
    require(link_info == json.loads((work / "links.json").read_text()), "Re-run make verify")
    files = inputs()
    qualification = read_record(work / "qualification.json")
    build = inventory(files, work, compiler, DEMOS)
    require(build == read_record(work / "verification.json"), "Run make qualify on the current build")
    check_report(qualification, build)
    dist.mkdir(exist_ok=True, parents=True)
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
    files["prebuilt/qualification.json"] = ((json.dumps(qualification, sort_keys=True, indent=2) + "\n").encode(), 0o644)
    for name in ("bfhost.o", "links.json"):
        files["prebuilt/" + name] = ((work / name).read_bytes(), 0o644)
    metadata = {key: build[key] for key in ("runtime", "target", "blood", "compiler", "clang")}
    files["prebuilt/build.json"] = ((json.dumps(metadata, indent=2) + "\n").encode(), 0o644)
    write_kit(kit, prefix, files)
    sums = "".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n" for p in [source, memory, kit])
    (dist / (prefix + "-SHA256SUMS")).write_text(sums)
    print(sums, end="")


if __name__ == "__main__":
    main()
