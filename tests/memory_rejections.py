#!/usr/bin/env python3
"""Check the public memory API from a separate Blood consumer package."""
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
BLOOD = os.environ.get("BLOOD", "blood")

MANIFEST = """Package {
    name: "consumer",
    entry: "consumer.main",
    caps: [],
    deps: [Dep { name: "brt_memory", source: .Path { path: "../memory" }, caps: [] }]
}
"""

CASES = {
    "valid": """
        let box = brt_memory.PinnedBox.new(7u64)
        assert box.view_of()[0] == 7u64
        brt_memory.PinnedBox.release(move box)
    """,
    "reuse": """
        let box = brt_memory.PinnedBox.new(7u64)
        brt_memory.PinnedBox.release(move box)
        assert box.view_of()[0] == 7u64
    """,
    "forget": """
        let box = brt_memory.PinnedBox.new(7u64)
    """,
    "private": """
        let box = brt_memory.PinnedBox.new(7u64)
        let value = box.inner
        brt_memory.PinnedBox.release(move box)
    """,
    "escaped_view": """
        let box = brt_memory.PinnedBox.new(7u64)
        let v = box.view_of()
        brt_memory.PinnedBox.release(move box)
        assert v[0] == 7u64
    """,
    "forge_key": """
        let key = brt_memory.CompletionKey { id: 1u64 }
    """,
    "reuse_key": """
        let (request, key) = brt_memory.PendingRequest.start(7u64)
        let result = brt_memory.PendingRequest.finish_matched(move request, move key)
        let (other, unused) = brt_memory.PendingRequest.start(8u64)
        let again = brt_memory.PendingRequest.finish_matched(move other, move key)
    """,
    "buffer_after_submit": """
        let .Some(buf) = brt_memory.PinnedBuffer.new(4) else { return 1 }
        let (request, key) = brt_memory.PendingRequest.start(move buf)
        assert buf.write(0, b"x")
        let done = brt_memory.PendingRequest.finish_matched(move request, move key)
        brt_memory.PinnedBuffer.release(move done)
    """,
    "early_release": """
        let .Some(buf) = brt_memory.PinnedBuffer.new(4) else { return 1 }
        let (request, key) = brt_memory.PendingRequest.start(move buf)
        request.request_cancel()
        brt_memory.PinnedBuffer.release(move request.resource)
    """,
    "forget_pool": """
        let .Some(pool) = brt_memory.BufferPool.new(1, 4, 4) else { return 1 }
    """,
    "borrow_across_submission": """
        let .Some(buf) = brt_memory.PinnedBuffer.new(4) else { return 1 }
        let borrowed = buf.view_of()
        let (request, key) = brt_memory.PendingRequest.start(move buf)
        assert borrowed[0] == 0u8
        let done = brt_memory.PendingRequest.finish_matched(move request, move key)
        brt_memory.PinnedBuffer.release(move done)
    """,
    "escape_writer": """
        let .Some(buf) = brt_memory.PinnedBuffer.new(4) else { return 1 }
        let escaped: [u8] = buf.with_mut { mut dst => dst }
        brt_memory.PinnedBuffer.release(move buf)
        assert escaped[0] == 0u8
    """,
}
EXPECTED = {
    "reuse": r"use_after_move",
    "forget": r"linear_not_consumed",
    "private": r"\bsealed_field_read\b",
    "escaped_view": r"\b(live_view|borrow_conflict|move_while_borrowed)\b",
    "forge_key": r"\bprivacy_violation\b",
    "reuse_key": r"use_after_move",
    "buffer_after_submit": r"use_after_move",
    "early_release": r"sealed_field_read|privacy_violation",
    "forget_pool": r"linear_not_consumed",
    "borrow_across_submission": r"live_view|borrow_conflict|move_while_borrowed",
    "escape_writer": r"view_escapes|live_view|borrow_conflict|move_while_borrowed",
}


def main():
    with tempfile.TemporaryDirectory(prefix="blood-memory-") as temp:
        root = Path(temp)
        (root / "workspace.blood").write_text('Workspace { members: ["memory", "consumer"] }\n')
        shutil.copytree(ROOT / "packages/memory", root / "memory",
                        ignore=shutil.ignore_patterns(".blood", ".work"))
        consumer = root / "consumer"
        consumer.mkdir()
        (consumer / "package.blood").write_text(MANIFEST)
        for name, body in CASES.items():
            (consumer / "main.blood").write_text(
                "namespace consumer\npub fn main() -> u8 {\n" + body + "\n0\n}\n")
            result = subprocess.run([BLOOD, "check"], cwd=consumer, text=True, timeout=90,
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            if name == "valid":
                ok = result.returncode == 0
            else:
                ok = result.returncode != 0 and re.search(EXPECTED[name], result.stdout, re.I)
            if not ok:
                raise SystemExit(f"{name}: unexpected result {result.returncode}\n{result.stdout}")
            print(f"PASS {name}")


if __name__ == "__main__":
    main()
