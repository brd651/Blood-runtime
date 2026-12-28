#!/usr/bin/env python3
"""Require real Linux features and repeat bounded workloads on both builds."""
import json
import os
import platform
import resource
import subprocess
import time

from audit_link import require
from features import PROBES, check_hardware
from verify import DEMOS, ROOT, environment
from release import inputs, inventory, read_record, check_report, check_run, check_numa, check_soak


def invoke(exe, *args, cpus=None, fd_limit=None, timeout=60):
    def restrict():
        if cpus is not None:
            os.sched_setaffinity(0, cpus)
        if fd_limit is not None:
            resource.setrlimit(resource.RLIMIT_NOFILE, (fd_limit, fd_limit))

    result = subprocess.run([exe, *args], env=dict(os.environ, BLOOD_THREADS="4"),
                            preexec_fn=restrict if cpus or fd_limit else None, cwd=ROOT,
                            text=True, capture_output=True, timeout=timeout)
    if result.returncode == 77:
        raise RuntimeError(f"{exe.name} requires an unavailable Linux feature. Strict qualification failed.")
    require(result.returncode == 0, f"{exe.name} {args} exited {result.returncode}: "
            f"{result.stderr or result.stdout}")
    return result.stdout


def scale(directory, constrained=False):
    result = json.loads(invoke(directory / "scale_demo", "--stress",
                               fd_limit=64 if constrained else None))
    return result


def workloads(directory):
    cancellation = json.loads(invoke(directory / "asyncio_demo", "--ring-strict", "--stress"))
    drain = json.loads(invoke(directory / "asyncio_demo", "--drain-strict", timeout=10))
    atomic = json.loads(invoke(directory / "atomic_demo", "--stress"))
    large = json.loads(invoke(directory / "atomic_demo", "--large-stress", timeout=30))
    lifecycle = json.loads(invoke(directory / "lifecycle_demo", "--stress", fd_limit=64))
    queues = json.loads(invoke(directory / "profile_demo", "--stress"))
    relay = json.loads(invoke(directory / "relay_demo", "--stress"))
    probes = PROBES.copy()
    multi = os.environ.get("BRT_REQUIRE_MULTI", "0")
    require(multi in ("0", "1"), "Set BRT_REQUIRE_MULTI to 0 or 1")
    if multi == "1":
        probes["hardware_demo"] = "--require-multi"
    features = {name: json.loads(invoke(directory / name, argument))
                for name, argument in probes.items()}
    check_hardware(features["hardware_demo"], require_multi=multi == "1")
    return dict(features=features, ring="strict", cancellation=cancellation, queue=queues, relay=relay,
                reactor=scale(directory), atomic=atomic, lifecycle=lifecycle, drain=drain, large=large)


def qualify(directory, rounds, seconds):
    for example in ("mmsg_demo", "offload_demo"):
        for family in ("--udp4", "--udp6"):
            invoke(directory / example, family)
    allowed = sorted(os.sched_getaffinity(0))
    require(len(allowed) >= 2, "Strict qualification needs two allowed CPUs")
    for mask in ({allowed[0]}, {allowed[0], allowed[-1]}):
        invoke(directory / "topology_demo", cpus=mask)

    numa = json.loads(invoke(directory / "numa_demo", "--probe"))
    check_numa(numa)
    print(f"PASS {directory.name} NUMA policy and two pages on node {numa['node']}", flush=True)
    limited = scale(directory, constrained=True)
    bench = json.loads(invoke(directory / "profile_demo", "--bench"))
    runs = []
    for i in range(rounds):
        result = workloads(directory)
        check_run(result)
        runs.append(result)
        print(f"PASS {directory.name} stress {i+1}/{rounds} including {len(PROBES)} feature checks", flush=True)
    print(f"Running {directory.name} soak for {seconds} seconds", flush=True)
    soak = json.loads(invoke(directory / "soak_demo", "--seconds", str(seconds), timeout=seconds+30))
    check_soak(soak, seconds)
    print(f"PASS {directory.name} soak with {soak['cycles']} complete cycles", flush=True)
    return dict(numa=numa, soak=soak, udp=["IPv4", "IPv6"], affinity_widths=[1, 2], reduced_limit=limited,
                benchmark=bench, runs=runs)


def main():
    _, work, compiler = environment()
    (work / "qualification.json").unlink(missing_ok=True)
    rounds = int(os.environ.get("BRT_ROUNDS", "3"))
    require(1 <= rounds <= 10000, "Set BRT_ROUNDS between 1 and 10000")
    seconds = int(os.environ.get("BRT_SOAK_SECONDS", "2"))
    require(1 <= seconds <= 86400, "Set BRT_SOAK_SECONDS between 1 and 86400")
    started = time.monotonic_ns()
    links = json.loads((work / "links.json").read_text())
    require(set(links) == set(DEMOS) | {"flowcount"}, "Run make verify on this source first")
    build = inventory(inputs(), work, compiler, DEMOS)
    require(build == read_record(work / "verification.json"), "Build changed. Run make verify again.")
    require(build["static"] == {k: v["sha256"] for k, v in links.items()}, "Static build changed")
    report = dict(build, kernel=platform.release(), rounds=rounds, soak_seconds=seconds)
    for mode in ("ordinary", "static"):
        report[mode] = dict(sha256=build[mode], **qualify(work / mode, rounds, seconds))
    report.update(elapsed_ns=time.monotonic_ns() - started, passed=True)
    check_report(report, inventory(inputs(), work, compiler, DEMOS))
    (work / "qualification.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(f"PASS strict Linux qualification on Blood {compiler} with {2 * rounds} stress runs")


if __name__ == "__main__":
    main()
