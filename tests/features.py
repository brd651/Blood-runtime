"""Validate the native workloads required in each strict qualification round."""
from audit_link import require

PROBES = {
    "net_demo": "--stress",
    "fixed_demo": "--stress",
    "executor_demo": "--stress",
    "ringnet_demo": "--stress",
    "recovery_demo": "--stress",
    "hardware_demo": "--bench",
    "loop_demo": "--stress",
    "scheduler_demo": "--stress",
    "sync_demo": "--stress",
    "transport_demo": "--stress",
    "observe_demo": "--stress",
    "filesystem_demo": "--stress",
    "blocking_demo": "--stress",
    "resources_demo": "--stress",
    "placement_demo": "--stress",
    "shared_demo": "--stress",
    "resilience_demo": "--stress",
}


def fields(result, **expected):
    for name, value in expected.items():
        require(name in result and type(result[name]) is type(value) and result[name] == value, result)


def positive(value):
    return type(value) is int and value > 0


def check_features(results):
    require(set(results) == set(PROBES), "Missing or unexpected qualification workloads")
    fields(results["net_demo"], tcp4=True, tcp6=True, udp4=True, udp6=True, multicast=True,
           tuning=True, timeout=True, cancelled=True, valid=True)
    fields(results["fixed_demo"], backend="ring", iterations=64, fixed_reads=64, fixed_writes=64,
           registered_files=1, normal_writes=64, forwarded=64, valid=True)
    tasks = results["executor_demo"]
    fields(tasks, suite="executor", passed=True, tasks=600, completed=400, cancelled=200,
           timer_wakes=400, notifications=400)
    require(positive(tasks["elapsed_ns"]), tasks)
    fields(results["ringnet_demo"], suite="ringnet", passed=True, multishot_received=8,
           recycled=8, sends=1, receives=1, cancelled=True, fixed_socket=True)
    recovery = results["recovery_demo"]
    fields(recovery, cycles=32, retries=32, bytes=32*4096*2, valid=True, fd_after=recovery["fd_before"])
    require(positive(recovery["fd_before"]) and positive(recovery["elapsed_ns"]), recovery)
    check_hardware(results["hardware_demo"])
    fields(results["loop_demo"], ready=1024, ring=1, timer=1, completed=1026, valid=True)
    fields(results["scheduler_demo"], suite="scheduler", passed=True, submitted=4096, completed=4096)
    sched = results["scheduler_demo"]
    require(type(sched["workers"]) is int and 1 <= sched["workers"] <= 4 and
            type(sched["stolen"]) is int and 0 <= sched["stolen"] <= 4096 and positive(sched["elapsed_ns"]), sched)
    fields(results["sync_demo"], suite="sync", passed=True, operations=400, notifications=300, cancelled=100)
    require(positive(results["sync_demo"]["elapsed_ns"]), results["sync_demo"])
    fields(results["transport_demo"], suite="transport", passed=True, relay_rounds=1000, bytes=5000,
                                      accepted=8, buffer_leases=1000, cancelled=True)
    fields(results["observe_demo"], suite="observe", passed=True, rounds=1000, dispatches=3000, waits=1000,
                                    completed=1000, cancelled=1000, failures=1000, contentions=1000,
                                    peak_bytes=64, live_bytes=0, retained=256)
    trace = results["observe_demo"]
    require(positive(trace["elapsed_ns"]) and 0 <= trace["latency_p50_ns"] <= trace["latency_p99_ns"] and
            0 <= trace["wait_p99_ns"] <= trace["wait_total_ns"], trace)
    fields(results["filesystem_demo"], buffered=True, direct=True, flush=True, rejected=True, completed=8,
                                       valid=True)
    fields(results["blocking_demo"], completed=8, cancelled=1, full=True, wake=True, valid=True)
    fields(results["resources_demo"], suite="resources", passed=True, rounds=10000, reserved=20000,
                                      released=20000, rejected=10000, stale_rejected=10000, outstanding=0)
    fields(results["placement_demo"], bound=True, leases=64, reused=60, valid=True)
    placement = results["placement_demo"]
    require(type(placement["node"]) is int and 0 <= placement["node"] < 64 and
            placement["page_mode"] in ("ordinary","transparent","huge") and
            results["hardware_demo"]["allowed_nodes"] & (1 << placement["node"]), placement)
    fields(results["shared_demo"], suite="shared", passed=True, frames=10000, bytes=sum(i % 129 for i in
                                   range(10000)))
    require(positive(results["shared_demo"]["elapsed_ns"]), results["shared_demo"])
    fields(results["resilience_demo"], isolation=True, retry=True, probe=True, stale=True, grace=True,
                                       unknown=True, io=True, valid=True)


def check_hardware(sample, require_multi=False):
    mask = sample["allowed_nodes"]
    require(positive(mask) and mask < 1 << 64, sample)
    count = mask.bit_count()
    fields(sample, status="verified", nodes=count, verified_nodes=count, affinity_restored=True,
           bytes_per_run=65536, checksum=8192, errno=None)
    eligible = sample["cpu_nodes"]
    require(type(eligible) is int and eligible >= 0 and eligible & mask == eligible, sample)
    local = sample["local_ns"]
    require(positive(local) if eligible else local is None, sample)
    if eligible.bit_count() >= 2:
        fields(sample, cross_node="verified", interleave="verified", trials=count+2)
        require(positive(sample["remote_ns"]), sample)
    else:
        require(not require_multi, "Production qualification needs two CPU-associated NUMA nodes")
        fields(sample, cross_node="untested", interleave="untested", trials=count, remote_ns=None)
