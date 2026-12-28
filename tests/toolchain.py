"""Use the workspace compiler for the runtime and all isolated test builds."""
import os
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def pinned_version():
    manifest = (ROOT / "workspace.blood").read_text()
    pins = re.findall(r'\btoolchain\s*:\s*"(\d+\.\d+\.\d+)"', re.sub(r"//[^\n]*", "", manifest))
    if len(pins) != 1:
        raise SystemExit("Set one Blood release in workspace.blood with blood toolchain use X.Y.Z")
    return pins[0]


def select_compiler():
    expected = pinned_version()
    # Scratch projects and the host build run outside the pinned workspace.
    os.environ["BLOOD_TOOLCHAIN"] = expected
    os.environ.setdefault("BLOOD_OFFLINE", "1")
    cli = os.environ.get("BLOOD", "blood")
    reported = subprocess.check_output([cli, "--version"], cwd=ROOT, text=True, timeout=15).split()
    if reported[:2] != ["blood", expected]:
        raise SystemExit(f"Expected Blood {expected} from workspace.blood, got {' '.join(reported)}")
    return expected


if __name__ == "__main__":
    print(select_compiler())
