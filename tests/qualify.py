#!/usr/bin/env python3
"""Require real Linux features and repeat bounded workloads on both builds."""
import hashlib
import json
import os
import platform
import resource
import subprocess
import time

from audit_link import require
from verify import DEMOS, ROOT, environment


def invoke(exe, *args, cpus=None, fd_limit=None):
    def restrict():
        if cpus is not None:
            os.sched_setaffinity(0, cpus)
        if fd_limit is not None:
            resource.setrlimit(resource.RLIMIT_NOFILE, (fd_limit, fd_limit))

    result = subprocess.run([exe, *args], env=dict(os.environ, BLOOD_THREADS="4"),
                            preexec_fn=restrict if cpus or fd_limit else None, cwd=ROOT,
                            text=True, capture_output=True, timeout=60)
    if result.returncode == 77:
        raise RuntimeError(f"{exe.name} requires io_uring. Strict qualification cannot use fallback.")
    require(result.returncode == 0, f"{exe.name} {args} exited {result.returncode}: "
            f"{result.stderr or result.stdout}")
    return result.stdout


def scale(directory, constrained=False):
    result = json.loads(invoke(directory / "scale_demo", "--stress",
                               fd_limit=64 if constrained else None))
    count = result["registered"]
    require(result["valid"] and result["errors"] == 0 and result["rounds"] == 8, result)
    require(result["signals"] == result["delivered"] == count * 8, result)
    require((48 <= count < 64) if constrained else count == 1024, result)
    return result


def workloads(directory):
    invoke(directory / "asyncio_demo", "--ring-strict", "--stress")
    queues = json.loads(invoke(directory / "profile_demo", "--stress"))
    require(queues["valid"] and queues["sent"] == queues["received"] == 100000, queues)
    require(queues["checksum"] == 4999950000 and queues["errors"] ==
            queues["live_leases"] == queues["queued"] == 0, queues)
    relay = json.loads(invoke(directory / "relay_demo", "--stress"))
    require(relay["valid"] and relay["sent"] == relay["received"] == 100000, relay)
    require(relay["resumes"] == 6250 and relay["mismatch"] ==
            relay["dropped"] == relay["pending"] == 0, relay)
    require(0 <= relay["batch_p50_ns"] <= relay["batch_p95_ns"] <= relay["elapsed_ns"], relay)
    return dict(ring="strict", queue=queues, relay=relay, reactor=scale(directory))


def qualify(directory, rounds):
    for example in ("mmsg_demo", "offload_demo"):
        for family in ("--udp4", "--udp6"):
            invoke(directory / example, family)
    allowed = sorted(os.sched_getaffinity(0))
    require(len(allowed) >= 2, "Strict qualification needs two allowed CPUs")
    for mask in ({allowed[0]}, {allowed[0], allowed[-1]}):
        invoke(directory / "topology_demo", cpus=mask)

    limited = scale(directory, constrained=True)
    bench = json.loads(invoke(directory / "profile_demo", "--bench"))
    require(bench["samples"] == 5 and bench["operations"] == 1000000 and bench["lost"] == 0, bench)
    require(bench["checksum"] == sum(i & 255 for i in range(200000)), bench)
    require(bench["baseline_ns"] > 0 and
            0 <= bench["reuse_p50_ns"] <= bench["reuse_p95_ns"] <= bench["reuse_ns"], bench)
    runs = []
    for i in range(rounds):
        runs.append(workloads(directory))
        print(f"PASS {directory.name} stress {i+1}/{rounds} on io_uring, queues, relay and epoll", flush=True)
    return dict(udp=["IPv4", "IPv6"], affinity_widths=[1, 2], reduced_limit=limited,
                benchmark=bench, runs=runs)


def main():
    _, work, compiler = environment()
    rounds = int(os.environ.get("BRT_ROUNDS", "3"))
    require(1 <= rounds <= 10000, "Set BRT_ROUNDS between 1 and 10000")
    started = time.monotonic_ns()
    links = json.loads((work / "links.json").read_text())
    require(set(links) == set(DEMOS) | {"flowcount"}, "Run make verify on this source first")
    report = dict(runtime=(ROOT / "VERSION").read_text().strip(), blood=compiler,
                  target="linux-x86_64", kernel=platform.release(), rounds=rounds)
    for mode in ("ordinary", "static"):
        directory = work / mode
        hashes = {name: hashlib.sha256((directory / name).read_bytes()).hexdigest()
                  for name in (links if mode == "static" else DEMOS)}
        if mode == "static":
            require(hashes == {k: v["sha256"] for k, v in links.items()}, "Static build changed")
        report[mode] = dict(sha256=hashes, **qualify(directory, rounds))
    report["elapsed_ns"] = time.monotonic_ns() - started
    (work / "qualification.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(f"PASS strict Linux qualification on Blood {compiler} with {2 * rounds} stress runs")


if __name__ == "__main__":
    main()
