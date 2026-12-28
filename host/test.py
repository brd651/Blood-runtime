#!/usr/bin/env python3
"""Exercise a built flowcount executable using only the standard library."""
import os
import subprocess
import sys
import tempfile

binary = os.path.abspath(sys.argv[1])
def run(data):
    return subprocess.run([binary], input=data, capture_output=True)

for data, expected in [
    (b"", b"0\t0\t0\n"),
    (b"\n \t\r\n", b"0\t5\t3\n"),
    (b'{"a":1}\n{"b":2}', b"2\t15\t7\n"),
    (b"x" * 2000000 + b"\n\n", b"1\t2000002\t2000000\n"),
    (b"\n".join([b"abc"] * 100000), b"100000\t399999\t3\n"),
]:
    result = run(data)
    assert result.returncode == 0 and result.stdout == expected, result

with tempfile.NamedTemporaryFile() as f:
    f.write(b"hello\nworld")
    f.flush()
    result = subprocess.run([binary, f.name], capture_output=True)
    assert result.returncode == 0 and result.stdout == b"2\t11\t5\n", result
    result = subprocess.run([binary, f.name, f.name], capture_output=True)
    assert result.returncode == 2, result
    result = subprocess.run([binary, f.name + ".missing"], capture_output=True)
    assert result.returncode == 1, result
fd = os.open(".", os.O_RDONLY)
try:
    result = subprocess.run([binary], stdin=fd, capture_output=True)
    assert result.returncode == 1, result
finally:
    os.close(fd)
with open("/dev/full", "wb") as full:
    result = subprocess.run([binary], input=b"x\n", stdout=full)
    assert result.returncode == 1, result
headers = subprocess.check_output(["readelf", "-lW", binary], text=True)
dynamic = subprocess.check_output(["readelf", "-dW", binary], text=True)
assert "INTERP" not in headers and "(NEEDED)" not in dynamic
print("flowcount tests passed; no ELF interpreter or dynamic dependencies")
