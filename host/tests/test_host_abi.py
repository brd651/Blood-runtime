"""Inspect a release host object and the compiler boundary."""
import os
from pathlib import Path
import re
import subprocess

root = Path(__file__).resolve().parents[1]
host = Path(os.environ.get("BRT_WORK", str(root.parent / ".work"))) / "bfhost.o"

def run(*args):
    return subprocess.check_output(args, text=True)

assert not list(root.rglob("*.ll")), "unexpected handwritten IR"
assert not list(root.rglob("*.c")), "unexpected C source"
assert {p.name for p in root.rglob("*.s")} == {"start.s", "syscall.s", "linux_abi.s"}
for p in root.rglob("*.s"):
    assert not re.search(r"\bcmpxchg\w*\b|\bbf_(?:byte|put|invoke|cas|load|store|destroy|hook)\b", p.read_text())
public = {line.split()[-1] for line in run("nm", "-g", "--defined-only", str(host)).splitlines() if len(line.split()) == 3}
required = {name for p in (root / "host").glob("*.blood")
            for name in re.findall(r"^pub fn abi_(\w+)\(", p.read_text(), re.M)}
assert {"sendmmsg", "recvmmsg", "epoll_create1", "epoll_ctl", "epoll_wait", "eventfd",
        "timerfd_create", "timerfd_settime", "timerfd_gettime"} <= required
assert required <= public, required - public
assert not any(s.startswith(("bf_export_", "bf_test")) for s in public)
missing = {line.split()[-1] for line in run("nm", "-u", str(host)).splitlines()}
assert missing == {"main", "__init_array_start", "__init_array_end"}, missing
assert {"bf_load_u8", "bf_store_u8", "bf_byte", "bf_put", "bf_load", "bf_store",
        "bf_tid", "bf_cas", "bf_acquire", "bf_release", "bf_invoke", "bf_hook", "bf_destroy"} <= public
cas = run("objdump", "-d", "--disassemble=bf_cas", str(host))
assert re.search(r"lock\s+cmpxchg", cas), "CAS lost atomicity"
for op in ("bf_acquire", "bf_release", "bf_tid"):
    asm = run("objdump", "-d", "--disassemble=" + op, str(host))
    assert "<" + op + ">:" in asm and re.search(r"\bmov", asm), op
print(f"PASS {len(required)} host exports, ABI dependencies and atomic instruction checks")
