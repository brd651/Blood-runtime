#!/usr/bin/env python3
"""Exercise freestanding startup before TLS, using the release build path."""
from pathlib import Path
import json
import re
import resource
import signal
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1]
runtime = root
import os
host = Path(os.environ.get("BRT_WORK", str(root.parent / ".work"))) / "bfhost.o"
sections = subprocess.check_output(["readelf", "-SW", host], text=True)
storage = next(line for line in sections.splitlines() if ".bss.bfdata " in line)
assert re.search(r"\.bss\.bfdata\s+NOBITS\s+[0-9a-f]+\s+[0-9a-f]+\s+0*10008\s+00\s+WA\s+0\s+0\s+64\s*$", storage), storage
for name in ("host.sh", "build.sh", "boundary.sh"):
    script = (runtime / name).read_text()
    assert "call void @llvm.trap()" not in script, name

with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    (tmp / "main.blood").write_bytes((runtime / "tests/early.blood").read_bytes())
    package = (runtime / "package.blood").read_text().replace('"count"', '"early"').replace('"count.main"', '"early.main"')
    (tmp / "package.blood").write_text(package)
    exe = tmp / "early"
    subprocess.run(["bash", str(runtime / "build.sh"), str(exe), str(tmp), "early"], check=True)
    def no_core():
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    assert subprocess.run([exe], preexec_fn=no_core).returncode == 0
    assert subprocess.run([exe, "overflow"], preexec_fn=no_core).returncode == -signal.SIGILL
    # An unrecognized failure symbol must stop the build before final linking.
    unknown = tmp / "unknown.o"
    subprocess.run(["objcopy", "--redefine-sym", "main=__blood_trap_unrecognized",
                    host, unknown], check=True)
    proc = subprocess.run(["bash", runtime / "fatal-object.sh", tmp, unknown],
                          capture_output=True, text=True)
    assert proc.returncode != 0 and "Unrecognized bootstrap dependency: __blood_trap_unrecognized" in proc.stderr, proc
print("PASS pre-TLS success, overflow, unknown trap rejection and NOBITS storage")

