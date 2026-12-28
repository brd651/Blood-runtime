"""Validate the native workloads required in each strict qualification round."""
from audit_link import require

PROBES = {
    "net_demo": "--stress",
    "fixed_demo": "--stress",
    "executor_demo": "--stress",
    "ringnet_demo": "--stress",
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
