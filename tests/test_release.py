"""Reject missing qualification, stale build inputs and incomplete cancellation checks."""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import verify

from features import PROBES, check_features, check_hardware
from toolchain import pinned_version, select_compiler

from release import check_cancellation, check_report, source_id


def cancellation():
    return dict(backend="ring", valid=True, cancel_attempted=32, cancel_submitted=32,
                duplicate_rejected=32, unknown_rejected=64, closed=True, cancelled=31, late_writes=1)


def fixture():
    return dict(
        net_demo=dict(tcp4=True, tcp6=True, udp4=True, udp6=True, multicast=True,
                      tuning=True, timeout=True, cancelled=True, valid=True),
        fixed_demo=dict(backend="ring", iterations=64, fixed_reads=64, fixed_writes=64,
                        registered_files=1, normal_writes=64, forwarded=64, valid=True),
        executor_demo=dict(suite="executor", passed=True, tasks=600, completed=400, cancelled=200,
                           timer_wakes=400, notifications=400, elapsed_ns=1),
        ringnet_demo=dict(suite="ringnet", passed=True, multishot_received=8, recycled=8,
                          sends=1, receives=1, cancelled=True, fixed_socket=True),
        recovery_demo=dict(cycles=32, retries=32, bytes=262144, valid=True, fd_before=4, fd_after=4, elapsed_ns=1),
        hardware_demo=dict(status="verified", nodes=1, allowed_nodes=4, cpu_nodes=4, verified_nodes=1, trials=1,
                           affinity_restored=True, bytes_per_run=65536, checksum=8192, errno=None,
                           cross_node="untested", interleave="untested", local_ns=1, remote_ns=None),
        loop_demo=dict(ready=1024, ring=1, timer=1, completed=1026, valid=True),
        scheduler_demo=dict(suite="scheduler", passed=True, submitted=4096, completed=4096, stolen=20,
                            workers=4, elapsed_ns=100),
        sync_demo=dict(suite="sync", passed=True, operations=400, notifications=300, cancelled=100,
                       elapsed_ns=100),
        transport_demo=dict(suite="transport", passed=True, relay_rounds=1000, bytes=5000, accepted=8,
                            buffer_leases=1000, cancelled=True),
        observe_demo=dict(suite="observe", passed=True, rounds=1000, dispatches=3000, waits=1000,
                          completed=1000, cancelled=1000, failures=1000, contentions=1000, peak_bytes=64,
                          live_bytes=0, retained=256, latency_p50_ns=10, latency_p99_ns=16, wait_p99_ns=32,
                          wait_total_ns=1000, elapsed_ns=2000),
        filesystem_demo=dict(buffered=True, direct=True, flush=True, rejected=True, completed=8, valid=True),
        blocking_demo=dict(completed=8, cancelled=1, full=True, wake=True, valid=True),
        resources_demo=dict(suite="resources", passed=True, rounds=10000, reserved=20000, released=20000,
                            rejected=10000, stale_rejected=10000, outstanding=0),
        placement_demo=dict(bound=True, leases=64, reused=60, valid=True, page_mode="ordinary", node=2),
        shared_demo=dict(suite="shared", passed=True, frames=10000, bytes=sum(i % 129 for i in range(10000)),
                         elapsed_ns=100),
        resilience_demo=dict(isolation=True, retry=True, probe=True, stale=True, grace=True, unknown=True,
                             io=True, valid=True),
    )


class ReleaseTests(unittest.TestCase):
    def test_lint_failure_stops_verification_and_invalidates_records(self):
        # A failing linter must prevent old qualification records being reused.
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            records = [work / name for name in ("verification.json", "qualification.json")]
            for record in records:
                record.write_text("{}")
            failure = subprocess.CalledProcessError(1, ["blood", "lint", "--json"])
            with patch.object(verify, "environment", return_value=("blood", work, pinned_version())), \
                 patch.object(verify, "run", side_effect=[None, failure]) as run:
                with self.assertRaises(subprocess.CalledProcessError) as caught:
                    verify.main("verify")
                self.assertIs(caught.exception, failure)
                self.assertEqual([c.args for c in run.call_args_list], [("blood", "check"), ("blood", "lint", "--json")])
            for record in records:
                self.assertFalse(record.exists())

    def test_advice_blocks_verification_even_with_successful_compiler_exit(self):
        report = dict(schema_version=1, count=1, errors=0, warnings=0, advice=1,
                      findings=[dict(severity="advice", rule="unmarked_copy")])
        with patch.object(verify, "run", return_value=json.dumps(report)):
            with self.assertRaisesRegex(AssertionError, "unmarked_copy"):
                verify.lint("blood")

    def test_required_features(self):
        check_features(fixture())
        for name in PROBES:
            sample = fixture()
            sample.pop(name)
            with self.subTest(name=name), self.assertRaises(AssertionError):
                check_features(sample)
            sample = fixture()
            sample[name][next(iter(sample[name]))] = None
            with self.subTest(name=name), self.assertRaises(AssertionError):
                check_features(sample)

    def test_hardware_coverage(self):
        single = fixture()["hardware_demo"]
        with self.assertRaises(AssertionError):
            check_hardware(single, require_multi=True)
        multi = dict(single, nodes=2, verified_nodes=2, allowed_nodes=5, cpu_nodes=5, trials=4,
                     cross_node="verified", interleave="verified", remote_ns=3)
        check_hardware(multi, require_multi=True)
        for bad in (dict(trials=2), dict(cpu_nodes=1), dict(remote_ns=None), dict(interleave="untested"),
                    dict(allowed_nodes=4), dict(affinity_restored=False), dict(checksum=0)):
            with self.assertRaises(AssertionError):
                check_hardware(dict(multi, **bad))

    def test_only_pinned_compiler_is_accepted(self):
        expected = pinned_version()
        with patch.dict("os.environ", {}, clear=False), patch("toolchain.subprocess.check_output") as version:
            version.return_value = f"blood {expected} (test)"
            self.assertEqual(select_compiler(), expected)
            version.return_value = "blood 0.0.0 (mismatch)"
            with self.assertRaisesRegex(SystemExit, "Expected Blood"):
                select_compiler()

    def test_cancellation_races(self):
        for wins in (0, 1, 31, 32):
            check_cancellation(dict(cancellation(), cancelled=wins, late_writes=32-wins))
        for invalid in (dict(backend="blocking"), dict(valid=False), dict(closed=False), dict(cancel_submitted=0),
                        dict(cancelled=-1, late_writes=33), dict(late_writes=0),
                        dict(duplicate_rejected=0), dict(unknown_rejected=0)):
            with self.assertRaises(AssertionError):
                check_cancellation({**cancellation(), **invalid})

    def test_reports_do_not_change_build_identity(self):
        files = {"VERSION": (b"1.1.0", 0o644)}
        original = source_id(files)
        files["docs/qualification.json"] = (b"{}", 0o644)
        self.assertEqual(original, source_id(files))
        for name in ("packages/io/offload.blood", "tests/api.py", "host/start.s",
                     "package.lock", "docs/manifests-1.0.txt", "docs/api-1.1.txt", "docs/manifests-1.1.txt",
                     "examples/asyncio/main.blood"):
            self.assertNotEqual(original, source_id({**files, name: (b"changed", 0o644)}))

    def test_require_matching_verified_build(self):
        build = dict(runtime="1.1.0", target="linux-x86_64", blood=pinned_version(),
                     host_sha256="host", source_sha256="source", static={"app": "binary"})
        def scale(n):
            return dict(valid=True, registered=n, rounds=8, signals=n*8, delivered=n*8, errors=0)
        queue = dict(valid=True, sent=100000, received=100000, checksum=4999950000,
                     errors=0, live_leases=0, queued=0)
        relay = dict(valid=True, sent=100000, received=100000, resumes=6250, mismatch=0, dropped=0,
                     pending=0, batch_p50_ns=5, batch_p95_ns=10, elapsed_ns=100)
        atomic = dict(suite="atomic", passed=True, spsc_items=10000, mpmc_items=10000,
                      shared_items=10000, elapsed_ns=20)
        lifecycle = dict(valid=True, errors=0, rounds=1000, completed=1000, fd_before=4,
                         fd_after=4, exhausted=True, recovered=True)
        drain = dict(backend="ring", valid=True, pending=True, ready=True, completion=True,
                     mixed=True, cancelled=True, closed=True, elapsed_ns=20000000)
        large = dict(suite="atomic-large", passed=True, workers=4, capacity=1024,
                     expected=120000, received=120000, elapsed_ns=100)
        soak = dict(backend="ring", valid=True, seconds=2, elapsed_ns=2000000000, cycles=1000,
                    writes=8000, items=1024000, fd_before=4, fd_after=4, checkpoints=2, max_fd=4)
        numa = dict(status="verified", node=2, mask=4, resident_node=2, policy_verified=True,
                    policy="bind", bytes=8192, errno=None)
        run = dict(features=fixture(), ring="strict", drain=drain, large=large, cancellation=cancellation(), queue=queue, relay=relay,
                   reactor=scale(1024), atomic=atomic, lifecycle=lifecycle)
        bench = dict(samples=5, operations=1000000, lost=0, checksum=25493856, baseline_ns=20,
                     reuse_p50_ns=1, reuse_p95_ns=2, reuse_ns=10)
        result = dict(numa=numa, soak=soak, sha256=build["static"], runs=[run], reduced_limit=scale(60), benchmark=bench,
                      affinity_widths=[1, 2], udp=["IPv4", "IPv6"])
        report = dict(build, static=result, rounds=1, soak_seconds=2, passed=True)
        check_report(report, build)
        for key in build:
            with self.assertRaises(AssertionError):
                check_report(report, {**build, key: "stale"})
        for invalid in ({}, dict(report, passed=False), dict(report, rounds=0),
                        dict(report, rounds=2), dict(report, soak_seconds=3),
                        dict(report, soak_seconds=0), dict(report, static=dict(result, runs=[]))):
            with self.assertRaises(AssertionError):
                check_report(invalid, build)
        for key, changes in (("numa", dict(status="unavailable")), ("numa", dict(mask=1)),
                             ("numa", dict(resident_node=3)), ("numa", dict(resident_node=None)),
                             ("numa", dict(errno=1)), ("numa", dict(node=-1)), ("numa", dict(node=64)),
                             ("soak", dict(checkpoints=0)), ("soak", dict(max_fd=5)),
                             ("soak", dict(cycles=0)), ("soak", dict(writes=1)),
                             ("soak", dict(fd_after=5)), ("soak", dict(backend="blocking")),
                             ("soak", dict(elapsed_ns=1999999999))):
            invalid = {**result, key: {**result[key], **changes}}
            with self.subTest(changes=changes), self.assertRaises(AssertionError):
                check_report(dict(report, static=invalid), build)
        for key, changes in (("large", dict(received=119999)), ("large", dict(workers=1)),
                             ("large", dict(capacity=8)), ("drain", dict(pending=False)),
                             ("drain", dict(cancelled=False)), ("drain", dict(mixed=False)),
                             ("drain", dict(elapsed_ns=1)), ("atomic", dict(mpmc_items=9999)), ("atomic", dict(shared_items=0)),
                             ("lifecycle", dict(exhausted=False)), ("lifecycle", dict(recovered=False)),
                             ("lifecycle", dict(completed=999)), ("lifecycle", dict(fd_after=5))):
            invalid = {**run, key: {**run[key], **changes}}
            with self.subTest(changes=changes), self.assertRaises(AssertionError):
                check_report(dict(report, static=dict(result, runs=[invalid])), build)
        relay["dropped"] = 1
        with self.assertRaises(AssertionError):
            check_report(report, build)


if __name__ == "__main__":
    unittest.main()
