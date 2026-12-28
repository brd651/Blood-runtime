#!/usr/bin/env python3
"""Linux integration smoke for a trusted local supervisor_demo executable."""
import ctypes
import os
import select
import signal
import subprocess
import sys
import time

# The intermediary owns the guarded child until it exits on the handshake.
INTERMEDIARY = """
import os, subprocess, sys
p = subprocess.Popen([sys.argv[1], "guard", str(os.getpid())], stdout=sys.stdout)
print("child", p.pid, flush=True)
sys.stdin.buffer.read(1)
os._exit(0)
"""


def main():
    executable = os.path.abspath(sys.argv[1])
    subprocess.run([executable], check=True, timeout=5)
    subprocess.run([executable, "signal"], check=True, timeout=5)
    libc = ctypes.CDLL(None, use_errno=True)
    if libc.prctl(36, 1, 0, 0, 0) != 0:  # PR_SET_CHILD_SUBREAPER
        raise OSError(ctypes.get_errno(), "subreaper")
    parent = subprocess.Popen([sys.executable, "-c", INTERMEDIARY, executable],
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    child_fd = None
    child_pid = None
    try:
        deadline = time.monotonic() + 5
        data = b""
        while data.count(b"\n") < 2:
            remaining = deadline - time.monotonic()
            if remaining <= 0 or not select.select([parent.stdout], [], [], remaining)[0]:
                raise TimeoutError("guard readiness")
            chunk = os.read(parent.stdout.fileno(), 4096)
            if not chunk:
                raise RuntimeError("guard exited before readiness")
            data += chunk
            for line in data.split(b"\n")[:-1]:
                if line.startswith(b"child ") and child_fd is None:
                    child_pid = int(line.split()[1])
                    child_fd = os.pidfd_open(child_pid)
        if b"ready" not in data.splitlines() or child_fd is None:
            raise RuntimeError("invalid readiness")
        parent.stdin.write(b"x")
        parent.stdin.flush()
        if parent.wait(timeout=5) != 0:
            raise RuntimeError("intermediary failed")
        deadline = time.monotonic() + 5
        while True:
            pid, status = os.waitpid(child_pid, os.WNOHANG)
            if pid:
                child_pid = None
                if not os.WIFSIGNALED(status) or os.WTERMSIG(status) != signal.SIGTERM:
                    raise RuntimeError(f"unexpected child status {status}")
                break
            if time.monotonic() >= deadline:
                raise TimeoutError("parent-death delivery")
            time.sleep(0.01)
        print("PASS supervision, signal watcher delivery and close, and parent-death delivery")
    finally:
        if parent.poll() is None:
            parent.kill()
        parent.wait()
        if child_fd is not None:
            if child_pid is not None:
                try:
                    signal.pidfd_send_signal(child_fd, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                try:
                    os.waitpid(child_pid, 0)
                except ChildProcessError:
                    pass
            os.close(child_fd)
        parent.stdin.close()
        parent.stdout.close()


if __name__ == "__main__":
    main()
