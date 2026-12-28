"""Reject missing qualification, stale build inputs and incomplete cancellation checks."""
import unittest

from release import check_cancellation, check_report, source_id


def cancellation():
    return dict(backend="ring", valid=True, cancel_attempted=32, cancel_submitted=32,
                duplicate_rejected=32, unknown_rejected=64, closed=True, cancelled=31, late_writes=1)


class ReleaseTests(unittest.TestCase):
    def test_cancellation_races(self):
        for wins in (0, 1, 31, 32):
            check_cancellation(dict(cancellation(), cancelled=wins, late_writes=32-wins))
        for invalid in (dict(backend="blocking"), dict(valid=False), dict(closed=False), dict(cancel_submitted=0),
                        dict(cancelled=-1, late_writes=33), dict(late_writes=0),
                        dict(duplicate_rejected=0), dict(unknown_rejected=0)):
            with self.assertRaises(AssertionError):
                check_cancellation({**cancellation(), **invalid})

    def test_reports_do_not_change_build_identity(self):
        files = {"VERSION": (b"1.0.2", 0o644)}
        original = source_id(files)
        files["docs/qualification.json"] = (b"{}", 0o644)
        self.assertEqual(original, source_id(files))
        for name in ("packages/io/offload.blood", "tests/api.py", "host/start.s",
                     "docs/manifests-1.0.txt", "examples/asyncio/main.blood"):
            self.assertNotEqual(original, source_id({**files, name: (b"changed", 0o644)}))

    def test_require_matching_verified_build(self):
        build = dict(runtime="1.0.2", target="linux-x86_64", blood="0.0.25",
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
        run = dict(ring="strict", cancellation=cancellation(), queue=queue, relay=relay,
                   reactor=scale(1024), atomic=atomic, lifecycle=lifecycle)
        bench = dict(samples=5, operations=1000000, lost=0, checksum=25493856, baseline_ns=20,
                     reuse_p50_ns=1, reuse_p95_ns=2, reuse_ns=10)
        result = dict(sha256=build["static"], runs=[run], reduced_limit=scale(60), benchmark=bench,
                      affinity_widths=[1, 2], udp=["IPv4", "IPv6"])
        report = dict(build, static=result, rounds=1, passed=True)
        check_report(report, build)
        for key in build:
            with self.assertRaises(AssertionError):
                check_report(report, {**build, key: "stale"})
        for invalid in ({}, dict(report, passed=False), dict(report, rounds=0),
                        dict(report, rounds=2), dict(report, static=dict(result, runs=[]))):
            with self.assertRaises(AssertionError):
                check_report(invalid, build)
        for key, changes in (("atomic", dict(mpmc_items=9999)), ("atomic", dict(shared_items=0)),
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
