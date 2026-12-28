"""Check native Blood atomic lowering in the built Linux host object."""
import os
from pathlib import Path
import re
import subprocess

root = Path(__file__).resolve().parents[2]
host = Path(os.environ.get("BRT_WORK", root / ".work")) / "bfhost.o"


def section(name):
    return subprocess.check_output(["objdump", "-d", "-j", ".text." + name, host], text=True)


for width, reg in ((1, "%sil"), (2, "%si"), (4, "%esi"), (8, "%rsi")):
    load = section(f"bf_load{width}")
    store = section(f"bf_store{width}")
    assert re.search(r"\bmov\w*\s+\(%rdi\),%", load), (width, load)
    assert re.search(r"\bmov\w*\s+" + reg + r",\(%rdi\)", store), (width, store)
    assert re.search(r"\bxchg\w*\s+" + reg + r",\(%rdi\)", store), (width, store)
print("PASS native atomic load/store width and sequential consistency instructions")
