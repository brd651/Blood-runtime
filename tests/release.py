"""Keep verification, strict qualification and the shipped kit tied to one build."""
import hashlib
import json
import os
import subprocess
from pathlib import Path

from audit_link import require
from features import check_features

ROOT = Path(__file__).resolve().parents[1]
TARGET = "linux-x86_64"


def inputs():
    names = ["Makefile", "workspace.blood", "package.lock", ".gitignore", "VERSION", "README.md"]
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


def source_id(files):
    # Exclude prose and historical reports so publishing results cannot change
    # the identity of the tested build. The reviewed API baselines are inputs.
    content = {name: (mode, hashlib.sha256(data).hexdigest()) for name, (data, mode) in files.items()
               if name.startswith(("packages/", "examples/", "host/", "tests/", "tools/"))
               or name in ("Makefile", "workspace.blood", "package.lock", "VERSION")
               or (name.startswith(("docs/api-", "docs/manifests-")) and name.endswith(".txt"))}
    return hashlib.sha256(json.dumps(content, sort_keys=True).encode()).hexdigest()


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def identity(files, directory, compiler):
    return dict(runtime=files["VERSION"][0].decode().strip(), target=TARGET, blood=compiler,
                source_sha256=source_id(files), host_sha256=digest(directory / "bfhost.o"))


def inventory(files, work, compiler, demos):
    result = identity(files, work, compiler)
    for key, env in (("compiler", "BLOOD"), ("clang", "BLOOD_CC")):
        result[key] = subprocess.check_output([os.environ[env], "--version"], text=True,
                                              timeout=15).splitlines()[0]
    for mode in ("ordinary", "static"):
        names = (*demos, "flowcount") if mode == "static" else demos
        result[mode] = {name: digest(work / mode / name) for name in names}
    return result


def read_record(path):
    require(path.is_file(), f"Missing {path.name}. Run make qualify before packaging.")
    return json.loads(path.read_bytes())


def check_cancellation(result):
    require(result["backend"] == "ring" and result["valid"] is True and result["closed"] is True, result)
    for field in ("cancel_attempted", "cancel_submitted", "duplicate_rejected"):
        require(result[field] == 32, result)
    require(result["unknown_rejected"] == 64, result)
    require(result["cancelled"] >= 0 and result["late_writes"] >= 0 and
            result["cancelled"] + result["late_writes"] == result["cancel_submitted"], result)


def check_scale(result, constrained=False):
    count = result["registered"]
    require(result["valid"] and result["errors"] == 0 and result["rounds"] == 8, result)
    require(result["signals"] == result["delivered"] == count * 8, result)
    require((48 <= count < 64) if constrained else count == 1024, result)


def check_atomic(result):
    require(result["suite"] == "atomic" and result["passed"] is True, result)
    require(result["spsc_items"] == result["mpmc_items"] == result["shared_items"] == 10000, result)
    require(result["elapsed_ns"] > 0, result)


def check_lifecycle(result):
    require(result["valid"] is True and result["errors"] == 0, result)
    require(result["rounds"] == result["completed"] == 1000, result)
    require(0 < result["fd_before"] == result["fd_after"] <= 64, result)
    require(result["exhausted"] is True and result["recovered"] is True, result)


def check_numa(result):
    node = result["node"]
    require(result["status"] == "verified" and result["policy_verified"] is True and
            result["policy"] == "bind" and result["bytes"] == 8192, result)
    require(type(node) is int and 0 <= node < 64 and result["mask"] == 1 << node, result)
    require(type(result["resident_node"]) is int and result["resident_node"] == node and
            result["errno"] is None, result)


def check_soak(result, seconds):
    cycles = result["cycles"]
    require(result["valid"] is True and result["backend"] == "ring", result)
    require(result["seconds"] == seconds and result["elapsed_ns"] >= seconds * 1000000000, result)
    require(type(cycles) is int and cycles >= 2, result)
    require(result["writes"] == cycles * 8 and result["items"] == cycles * 1024, result)
    require(0 < result["fd_before"] == result["fd_after"], result)
    require(result["checkpoints"] == 1 + cycles // 512 and result["max_fd"] == result["fd_before"], result)


def check_run(run):
    require(run.get("ring") == "strict", "Strict io_uring results required")
    check_features(run["features"])
    check_cancellation(run["cancellation"])
    drain = run["drain"]
    require(drain["backend"] == "ring" and drain["elapsed_ns"] >= 20000000, drain)
    for key in ("valid", "pending", "ready", "completion", "mixed", "cancelled", "closed"):
        require(drain[key] is True, drain)
    large = run["large"]
    require(large["suite"] == "atomic-large" and large["passed"] is True, large)
    require(large["capacity"] == 1024 and large["workers"] == 4, large)
    require(large["expected"] == large["received"] == 120000 and large["elapsed_ns"] > 0, large)
    check_scale(run["reactor"])
    check_atomic(run["atomic"])
    check_lifecycle(run["lifecycle"])
    queues, relay = run["queue"], run["relay"]
    require(queues["valid"] and queues["sent"] == queues["received"] == 100000, queues)
    require(queues["checksum"] == 4999950000 and queues["errors"] ==
            queues["live_leases"] == queues["queued"] == 0, queues)
    require(relay["valid"] and relay["sent"] == relay["received"] == 100000, relay)
    require(relay["resumes"] == 6250 and relay["mismatch"] ==
            relay["dropped"] == relay["pending"] == 0, relay)
    require(0 <= relay["batch_p50_ns"] <= relay["batch_p95_ns"] <= relay["elapsed_ns"], relay)


def check_mode(mode, rounds, seconds):
    check_numa(mode["numa"])
    check_soak(mode["soak"], seconds)
    require(mode["udp"] == ["IPv4", "IPv6"] and mode["affinity_widths"] == [1, 2], mode)
    check_scale(mode["reduced_limit"], constrained=True)
    bench = mode["benchmark"]
    require(bench["samples"] == 5 and bench["operations"] == 1000000 and bench["lost"] == 0, bench)
    require(bench["checksum"] == sum(i & 255 for i in range(200000)), bench)
    require(bench["baseline_ns"] > 0 and
            0 <= bench["reuse_p50_ns"] <= bench["reuse_p95_ns"] <= bench["reuse_ns"], bench)
    require(len(mode["runs"]) == rounds, "Incomplete qualification")
    for run in mode["runs"]:
        check_run(run)


def check_report(report, build):
    require(report.get("passed") is True, "Missing strict qualification result")
    rounds = report.get("rounds")
    require(type(rounds) is int and 1 <= rounds <= 10000, "Invalid qualification round count")
    seconds = report.get("soak_seconds")
    require(type(seconds) is int and 1 <= seconds <= 86400, "Invalid soak duration")
    for key, value in build.items():
        if key in ("ordinary", "static"):
            require(report[key]["sha256"] == value, f"Unqualified {key} executables")
            check_mode(report[key], rounds, seconds)
        else:
            require(report.get(key) == value, f"Qualification mismatch for {key}. Run make qualify.")
