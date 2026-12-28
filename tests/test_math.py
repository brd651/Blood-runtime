"""Check the four binary64 ABI entries against the verifier's local libm."""
import ctypes
import itertools
import math
import os
from pathlib import Path
import random
import shutil
import struct
import subprocess
import tempfile

from audit_link import audit, require


ROOT = Path(__file__).resolve().parents[1]
NAMES = ("ceil", "floor", "trunc", "fmod")
ABS = 0x7fffffffffffffff
INF = 0x7ff0000000000000


def inputs():
    edges = [0, 1, 2, 3, 2**52 - 1, 2**52, 2**52 + 1,
             *(e << 52 for e in (1022, 1023, 1024, 1075, 2046)),
             INF - 1, INF, INF + 1, INF + 2**51]
    edges += [x | (1 << 63) for x in edges]
    yield from itertools.product(edges, repeat=2)
    # Check all binary exponents around powers of two.
    for exponent in range(1, 2047):
        for delta in (-1, 0, 1):
            x = (exponent << 52) + delta
            yield x, 3
            yield x | (1 << 63), 0x3fe8000000000000
    rng = random.Random(125)
    for _ in range(200000):
        yield rng.getrandbits(64), rng.getrandbits(64)


def check_results(data, actual):
    # Python's standard math module links the local system math functions.
    library = ctypes.CDLL(None)
    methods = []
    for name in NAMES:
        method = getattr(library, name)
        method.argtypes = [ctypes.c_double] * (2 if name == "fmod" else 1)
        method.restype = ctypes.c_double
        methods.append(method)
    require(len(actual) == 2 * len(data), "Truncated math probe results")
    for i, (x, y) in enumerate(struct.iter_unpack("<dd", data)):
        got = struct.unpack_from("<QQQQ", actual, 32 * i)
        for j, method in enumerate(methods):
            expected = method(x, y) if j == 3 else method(x)
            if math.isnan(expected):
                require((got[j] & ABS) > INF, f"Expected NaN at {NAMES[j]} pair {i}")
            else:
                bits = struct.unpack("<Q", struct.pack("<d", expected))[0]
                if got[j] != bits:
                    raise AssertionError((NAMES[j], x, y, hex(bits), hex(got[j])))
    print(f"PASS binary64 rounding and fmod for {len(data) // 16} pairs against libm")


def main():
    host = Path(os.environ["BRT_WORK"]) / "bfhost.o"
    with tempfile.TemporaryDirectory(prefix="brt-math-") as tmp:
        work = Path(tmp)
        package = work / "probe"
        package.mkdir()
        for path in (ROOT / "tests/math").glob("*.blood"):
            shutil.copyfile(path, package / path.name)
        # LLVM may fold ordinary math calls into intrinsics. Rename only the
        # public symbols on a disposable object to force real C ABI calls.
        args = ["objcopy"]
        for name in NAMES:
            args.extend(["--redefine-sym", f"{name}=brt_probe_{name}"])
        subprocess.run([*args, host, work / "bfhost.o"], check=True)
        exe = work / "math_probe"
        subprocess.run(["bash", ROOT / "host/build-hosted.sh", exe], cwd=package,
                       env=dict(os.environ, BRT_WORK=tmp), check=True, timeout=180)
        audit(work, [], [exe])
        public = subprocess.check_output(["nm", "-g", "--defined-only", exe], text=True)
        for name in NAMES:
            require(" T brt_probe_" + name + "\n" in public, f"Missing probe entry {name}")
        data = b"".join(struct.pack("<QQ", *pair) for pair in inputs())
        actual = subprocess.check_output([exe], input=data, timeout=30)
        check_results(data, actual)


if __name__ == "__main__":
    main()
