#!/usr/bin/env python3
"""Offline build and integration checks. Run from a trusted local checkout."""
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile

from audit_link import audit, inspect_elf, inspect_map, require
from features import PROBES
from toolchain import pinned_version, select_compiler
from release import inputs, source_id, inventory, identity, read_record, check_report

ROOT = Path(__file__).resolve().parents[1]
DEMOS = ("inspect_runtime", "runtime_demo", "pipeline_demo", "threads_demo",
         "ipc_demo", "supervisor_demo", "recorder_demo", "memory_demo", "mmsg_demo")
SELF_CHECKS = ("numa_demo", "soak_demo", "scale_demo", "relay_demo", "profile_demo", "topology_demo",
               "atomic_demo", "asyncio_demo", "offload_demo", "events_demo", "lifecycle_demo")
SELF_CHECKS += tuple(PROBES)
DEMOS += SELF_CHECKS
WIDTHS = (1, 4)


def run(*args, threads=None, capture=False, timeout=300):
    env = os.environ.copy()
    if threads is not None:
        env["BLOOD_THREADS"] = str(threads)
    return subprocess.run(args, env=env, cwd=ROOT, text=True, check=True,
                          stdout=subprocess.PIPE if capture else None,
                          timeout=timeout).stdout


def lint(blood):
    # Blood exits successfully for advice. Check the complete report as well.
    try:
        output = run(blood, "lint", "--json", capture=True)
    except subprocess.CalledProcessError as error:
        if error.stdout:
            print(error.stdout, file=sys.stderr)
        raise
    report = json.loads(output)
    require(report["schema_version"] == 1, "Review the Blood lint schema")
    require(report["count"] == report["errors"] == report["warnings"] == report["advice"] == 0
            and report["findings"] == [], output)
    print("PASS workspace lint (0 warnings, 0 advisories)", flush=True)


def tool(key, default):
    path = shutil.which(os.environ.get(key, default))
    if not path:
        sys.exit(f"Missing {default}. Set {key} to its executable path.")
    os.environ[key] = str(Path(path).absolute())
    return os.environ[key]


def environment():
    if not __debug__:
        sys.exit("Enable Python assertions for verification.")
    if (platform.system(), platform.machine(), os.sysconf("SC_PAGE_SIZE")) != ("Linux", "x86_64", 4096):
        sys.exit("This release targets Linux x86-64 with 4096-byte pages.")
    os.environ.update(LC_ALL="C", PYTHONDONTWRITEBYTECODE="1")
    os.environ.setdefault("BLOOD_OFFLINE", "1")
    blood = tool("BLOOD", "blood")
    cc = tool("BLOOD_CC", "clang")
    version = select_compiler()
    work = Path(os.environ.get("BRT_WORK", ROOT / ".work" / version)).resolve()
    work.mkdir(parents=True, exist_ok=True)
    os.environ["BRT_WORK"] = str(work)
    print(f"Blood {version} | {run(cc, '--version', capture=True).splitlines()[0]} | {work}", flush=True)
    return blood, work, version


def check_output(name, output, width):
    if name in PROBES:
        require(not output.strip(), f"{name} default mode should be silent")
        return
    if name in SELF_CHECKS or name in ("ipc_demo", "supervisor_demo", "mmsg_demo"):
        return  # These demos check their own results.
    data = json.loads(output)
    if name == "runtime_demo":
        s = data["stats"]
        require(data["phase"] == "stopped" and 1 <= data["workers"] <= width, data)
        require(s["accepted"] == s["completed"] == 6 and s["retries"] == 1, data)
        require(s["peak_bytes"] == 4096 and 0 < s["peak_jobs"] <= data["workers"], data)
        require(not any(s[k] for k in ("active", "active_bytes", "queued", "queued_bytes",
                                      "failed", "rejected", "unknown", "timed_out")), data)
    elif name == "recorder_demo":
        if width < 5:
            require(data["workers"] == 0 and data["phase"] == "refused", data)
        else:
            s = data["stats"]
            require(data["phase"] == "stopped" and data["workers"] == 4, data)
            require(s["completed"] == 2 and s["cancelled"] == 2 and s["dropped"] == 1, data)
            require(s["active"] == s["active_bytes"] == s["queued"] == 0, data)
            require(s["timed_out"] and s["peak_queued_bytes"] == 192, data)
    elif name == "pipeline_demo":
        require(data == dict(inputs=32, written=16, dropped=16, errors=0, valid=True), data)
    elif name == "memory_demo":
        require(data == dict(bytes=5, held_after_cancel=1, held_after_release=0), data)
    elif name == "threads_demo":
        require(data == [2, 4, 6, 8], data)
    elif name == "inspect_runtime":
        budget = min(data["runnable"], data["carriers"])
        if data["allowed_cpus"] is not None:
            budget = min(budget, data["allowed_cpus"])
        require(data["planned_workers"] == min(4, max(0, budget - 1)), data)
        require("fd_soft" in data and "available_bytes" in data, data)
        for cap in ("io_uring", "epoll"):
            require(data[cap] in ("available", "unavailable", "denied", "unknown"), data)
    else:
        raise ValueError(name)


def check_affinity(exe):
    # Constrain only the short-lived child. Let Blood choose its default
    # scheduler size so an explicit BLOOD_THREADS cannot hide inflated masks.
    cpus = sorted(os.sched_getaffinity(0))
    env = os.environ.copy()
    env.pop("BLOOD_THREADS", None)
    for subset in ({cpus[0]}, {cpus[0], cpus[-1]}):
        def restrict():
            os.sched_setaffinity(0, subset)
        info = json.loads(subprocess.check_output([exe], env=env, preexec_fn=restrict, timeout=10))
        require(info["allowed_cpus"] == len(subset) and 1 <= info["runnable"] <= len(subset), info)
        check_output("inspect_runtime", json.dumps(info), len(subset))
    print("PASS scheduler defaults respect inherited CPU affinity", flush=True)


def exercise(directory):
    check_affinity(directory / "inspect_runtime")
    # Force a real write failure and check both the exit status and its diagnostic.
    with open("/dev/full", "wb") as full:
        failed = subprocess.run([directory / "memory_demo"], cwd=ROOT, stdout=full,
                                stderr=subprocess.PIPE, text=True, timeout=10)
    require(failed.returncode == 3 and "Writing memory output failed." in failed.stderr, failed)
    print("PASS output failure reported on stderr", flush=True)
    for name in DEMOS:
        for width in (WIDTHS + (5,) if name == "recorder_demo" else WIDTHS):
            result = run(directory / name, threads=width, capture=True, timeout=20)
            check_output(name, result, width)
    for name, args, status in (("atomic_demo", ["--large-stress"], 19),
                               ("soak_demo", ["--seconds", "0"], 2),
                               ("soak_demo", ["--seconds", "86401"], 2)):
        result = subprocess.run([directory / name, *args], cwd=ROOT, env=dict(os.environ, BLOOD_THREADS="1"),
                                timeout=5, capture_output=True, text=True)
        require(result.returncode == status, f"Unexpected result for {name} {args}: {result}")
        if name == "atomic_demo":
            require(json.loads(result.stdout)["passed"] is False, "Unqualified single-worker result")
    run(sys.executable, "tests/test_supervisor.py", directory / "supervisor_demo",
        threads=1, timeout=30)
    print(f"PASS {directory.name} demos with one and four scheduler threads plus five for recorder shutdown", flush=True)


def reject_unexpected_inputs(work):
    sample = (work / "linkmaps/runtime_demo.map").read_text()
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "unexpected.map"
        for invalid in (sample + "LOAD /lib/libc.a\n", sample + "LOAD bfhost.o\n",
                        "\n".join(x for x in sample.splitlines() if "libblood_std" not in x)):
            path.write_text(invalid)
            try:
                inspect_map("negative test", path, False)
            except AssertionError:
                continue
            raise AssertionError("Unexpected linker inputs accepted")
    env = dict(os.environ, BF_CC=os.environ["BLOOD_CC"], BF_WORK=str(work), BF_TARGET="negative")
    result = subprocess.run([ROOT / "host/link-cc", "@unused", "-lunexpected"],
                            env=env, text=True, capture_output=True, timeout=10)
    require(result.returncode != 0 and "Unexpected library" in result.stderr, result)
    print("PASS rejected foreign library, unknown input, duplicate host and missing std archive", flush=True)


def build_demos(blood, directory, hosted):
    directory.mkdir(parents=True, exist_ok=True)
    for name in DEMOS:
        exe = directory / name
        if hosted:
            run("bash", "host/build-hosted.sh", exe, name + ".main")
        else:
            run(blood, "build", "--release", name + ".main", "-o", exe)
    return [directory / name for name in DEMOS]


def interrupt_checks(blood, work):
    # Never link the replacement poll into the signal test or runtime.
    for fixture, width in (("poll", 1), ("interrupt", 4)):
        with tempfile.TemporaryDirectory(dir=work, prefix=fixture + "-") as scratch:
            directory = Path(scratch)
            for pkg in ("packages/io", f"tests/{fixture}"):
                (directory / pkg).mkdir(parents=True)
                for source in (ROOT / pkg).glob("*.blood"):
                    shutil.copyfile(source, directory / pkg / source.name)
            (directory / "workspace.blood").write_text('Workspace { members: ["packages/io", "tests/*"] }\n')
            exe = directory / (fixture + "_test")
            subprocess.run([blood, "build", "--release", fixture + "_test.main", "-o", exe],
                           cwd=directory, check=True, timeout=300)
            run(exe, threads=width, timeout=5)
    print("PASS injected EINTR retry and pipe readiness deadline under signal delivery", flush=True)


def memory_checks(blood, work):
    run(sys.executable, "tests/memory_rejections.py")
    for mode in ("dev", "release"):
        exe = work / ("memory_native_" + mode)
        run(blood, "build", "--" + mode, "memory_native.main", "-o", exe)
        run(exe, timeout=20)
        print(f"PASS memory addresses, threaded writes and cooperative cancellation ({mode})", flush=True)


def smoke():
    kit = ROOT / "prebuilt"
    if not (kit / "links.json").is_file():
        sys.exit("The prebuilt kit is required for make smoke. Use make verify from source.")
    links = json.loads((kit / "links.json").read_text())
    require(set(links) == set(DEMOS) | {"flowcount"}, "Unexpected kit contents")
    for name, evidence in links.items():
        digest = inspect_elf(kit / "bin" / name, name == "flowcount")
        require(digest == evidence["sha256"], f"Digest mismatch for {name}")
    metadata = read_record(kit / "build.json")
    require(metadata["blood"] == pinned_version(), "Kit compiler differs from the workspace pin")
    build = identity(inputs(), kit, metadata["blood"])
    require(metadata["runtime"] == build["runtime"] and metadata["target"] == build["target"],
            "Unexpected kit version or target")
    build.update(compiler=metadata["compiler"], clang=metadata["clang"])
    build["static"] = {name: entry["sha256"] for name, entry in links.items()}
    check_report(read_record(kit / "qualification.json"), build)
    os.environ["BRT_WORK"] = str(kit)
    run(sys.executable, "host/tests/test_host_abi.py")
    run(sys.executable, "host/tests/test_atomics.py")
    run(sys.executable, "host/test.py", kit / "bin/flowcount")
    exercise(kit / "bin")


def main(stage):
    if stage == "lint":
        select_compiler()
        return lint(os.environ.get("BLOOD", "blood"))
    if stage == "smoke":
        return smoke()
    blood, work, version = environment()
    if stage == "verify":
        for name in ("verification.json", "qualification.json"):
            (work / name).unlink(missing_ok=True)
        original = source_id(inputs())
    if stage == "mmsg":
        run(blood, "test", "brt_io", "-k", "mmsg", "--engine", "native", threads=4)
        run("bash", "host/host.sh", work / "bfhost.o")
        run(sys.executable, "host/tests/test_host_abi.py")
        run(sys.executable, "host/tests/test_atomics.py")
        run("bash", "host/test-host.sh")
        demo = work / "static" / "mmsg_demo"
        demo.parent.mkdir(exist_ok=True)
        run("bash", "host/build-hosted.sh", demo, "mmsg_demo.main")
        audit(work, [], [demo])
        run(demo, timeout=10)
    if stage == "memory":
        for n in WIDTHS:
            run(blood, "test", "brt_memory", "memory_native", "--engine", "native", threads=n)
        demo = work / "memory_demo"
        run(blood, "build", "--release", "memory_demo.main", "-o", demo)
        check_output("memory_demo", run(demo, capture=True, timeout=20), 1)
    if stage in ("verify", "test", "check"):
        run(blood, "check")
        lint(blood)
    if stage == "verify":
        run(sys.executable, "tests/api.py")
        run(sys.executable, "tests/test_api.py")
        run(sys.executable, "tests/test_release.py")
    if stage in ("test", "verify"):
        for n in WIDTHS:
            flags = ("--release", "--guard=underflow") if n == 4 else ()
            run(blood, "test", "--engine", "native", *flags, threads=n)
        interrupt_checks(blood, work)
    if stage in ("memory", "test", "verify"):
        memory_checks(blood, work)
    if stage in ("examples", "verify"):
        build_demos(blood, work / "ordinary", False)
        exercise(work / "ordinary")
    if stage in ("host", "verify"):
        directory = work / "static"
        directory.mkdir(parents=True, exist_ok=True)
        run("bash", "host/host.sh", work / "bfhost.o")
        run(sys.executable, "host/tests/test_host_abi.py")
        run(sys.executable, "host/tests/test_atomics.py")
        run(sys.executable, "host/tests/test_bootstrap.py")
        run("bash", "host/test-host.sh")
        run(sys.executable, "tests/test_math.py")
        run("bash", "host/test_runtime.sh")
        minimal = directory / "flowcount"
        run("bash", "host/build.sh", minimal)
        run(sys.executable, "host/test.py", minimal)
        demos = build_demos(blood, directory, True)
        report = audit(work, [minimal], demos)
        reject_unexpected_inputs(work)
        exercise(directory)
        (work / "links.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
        print(f"PASS {len(report)} static executable and link map pairs")
    if stage == "verify":
        build = inventory(inputs(), work, version, DEMOS)
        require(original == build["source_sha256"], "Sources changed during verification")
        (work / "verification.json").write_text(json.dumps(build, sort_keys=True, indent=2) + "\n")
    print(f"PASS {stage} for Blood {version}")


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in ("check", "lint", "test", "memory", "mmsg", "examples", "host", "verify", "smoke"):
        sys.exit("usage: verify.py check|lint|test|memory|mmsg|examples|host|verify|smoke")
    main(sys.argv[1])
