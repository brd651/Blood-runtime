"""Regression tests for package requirement normalization."""
import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import api


class ManifestTests(unittest.TestCase):
    def test_metrics_capability_cannot_be_silently_granted(self):
        root = Path(__file__).resolve().parents[1]
        source = (root / "packages/metrics/package.blood").read_text()
        version = (root / "VERSION").read_text().strip()
        changed = source.replace("Package {", "Package { caps: [.Fs],", 1)
        self.assertNotEqual(api.manifest_line(source, version),
                            api.manifest_line(changed, version))

    def test_ffi_and_dependency_permissions_change_contract(self):
        source = '''Package { name: "x", version: "1.0.0",
          ffi: Ffi { symbols: ["read"] },
          deps: [Dep { name: "y", source: .Path { path: "../y" }, allow_ffi: true }] }'''
        original = api.manifest_line(source, "1.0.0")
        for changed in (source.replace('"read"', '"write"'),
                        source.replace("true", "false"),
                        source.replace("../y", "../z"),
                        source.replace('allow_ffi: true', 'caps: [.Fs], allow_ffi: true')):
            self.assertNotEqual(original, api.manifest_line(changed, "1.0.0"))

    def test_format_order_and_lockstep_patch(self):
        a = 'Package { name: "x", version: "1.0.0", caps: [.Fs, .Clock], ffi: Ffi { symbols: ["b", "a"] } }'
        b = 'Package { ffi: Ffi { symbols: ["a", "b"] }, caps: [.Clock,.Fs], // note\n version: "1.0.1", name: "x", test_caps: [.Scheduler] }'
        self.assertEqual(api.manifest_line(a, "1.0.0"), api.manifest_line(b, "1.0.1"))
        with self.assertRaises(ValueError):
            api.manifest_line(b, "1.0.0")

    def test_minor_release_preserves_prior_contracts(self):
        original = ["a | one", "b | two"]
        self.assertEqual(api.additions(["c | three", *original], original, "test"), ["c | three"])
        for invalid in (original[:1], ["a | one", "b | changed"], ["c | three"]):
            with self.assertRaisesRegex(ValueError, "Removed or changed"):
                api.additions(invalid, original, "test")

    def test_official_dependency_identity(self):
        src = 'Package { name: "x", version: "2.0.0", deps: [Dep { name: "ratelimit", source: .Blood }] }'
        expected = [{"name": "ratelimit", "source": "Blood", "caps": []}]
        self.assertEqual(api.manifest_line(src, "2.0.0")["deps"], expected)
        for change in (".Blood, allow_ffi: true", ".Git", '.Blood { path: "x" }'):
            with self.assertRaises(ValueError):
                api.manifest_line(src.replace(".Blood", change), "2.0.0")

    def test_unknown_syntax_fails_closed(self):
        for source in ('Package { name: "x", version: "1.0.0", mystery: true }',
                       'Package { name: "x", version: "1.0.0", ffi: Ffi { linux: Link {} } }',
                       'Package { name: "x", version: "1.0.0", caps: [.Fs], caps: [] }'):
            with self.assertRaises(ValueError):
                api.manifest_line(source, "1.0.0")


if __name__ == "__main__":
    unittest.main()
