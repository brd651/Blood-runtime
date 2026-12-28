"""Verify Linux runtime executables and GNU link maps. Adapted from BloodFlow."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess

def require(condition, message):
    if not condition:
        raise AssertionError(message)



def inspect_ring(path, check_submit=True):
    # The x86-64 mapping is shared with Linux. The public Blood pointer API
    # lowers to ordinary accesses. Review this pattern on compiler upgrades.
    asm = subprocess.check_output(["objdump", "-d", "--no-show-raw-insn", path], text=True)

    def method(name):
        pattern = (r"^[0-9a-f]+ <blood\$brt_asyncio_brt_asyncio\." + re.escape(name)
                   + r"\$[0-9a-f]+>:\n(.*?)(?=^[0-9a-f]+ <|\Z)")
        match = re.search(pattern, asm, re.M | re.S)
        require(match, f"Review io_uring code generation for {name}")
        return match[1]

    fence = r"(?:mfence|lock\s+orl?\s+\$0x0,)"
    reg32 = r"%(?:e[a-z]{2}|r\d+d)"
    read = r"movl?\s+\(%r\w+\)," + reg32
    write = r"movl?\s+" + reg32 + r",\(%r\w+\)"
    # Polling and deadline-aware draining share the same CQE reader and
    # publication step. Check the emitted helper and both of its call sites.
    completion = method("process_cqe")
    for path_name in ("Queue.poll", "Queue.drain_until"):
        require(".process_cqe$" in method(path_name), f"Review completion ordering in {path_name}")
    require(re.search(read + r"\s*\n\s*[0-9a-f]+:\s*" + fence, completion),
            "Review io_uring completion tail load and fence")
    require(re.search(fence + r".{0,450}?" + write, completion, re.S),
            "Review io_uring completion head store and fence")
    if check_submit:
        # The compiler inlines release into sqe_publish. The array slot must
        # be stored before the fence and the submission tail after it.
        publication = method("sqe_publish")
        require(re.search(write + r".{0,120}?" + fence + r".{0,450}?" + write, publication, re.S),
                "Review io_uring submission index, fence and tail store")
        require(re.search(r"\.sqe_publish\$.*?\.submit_one\$", method("Queue.submit"), re.S),
                "Review io_uring submission ordering")


def inspect_elf(path, minimal):
    name = path.name
    require(path.is_file(), f'Missing {name}')
    with path.open('rb') as f:
        header = f.read(20)
    require(len(header) == 20 and header[:6] == b'\x7fELF\x02\x01', f'{name}: not ELF64 little endian')
    kind, machine = struct.unpack_from('<HH', header, 16)
    require(kind == 2 and machine == 62, f'{name}: not x86-64 executable')
    with path.open('rb') as f:
        f.seek(24)
        require(struct.unpack('<Q', f.read(8))[0] != 0, f'{name}: no executable entry')
    info = subprocess.check_output(['readelf', '-lW', '-dW', '--dyn-syms', str(path)], text=True)
    require(not re.search(r'^\s*INTERP\s', info, re.M), f'{name}: interpreter')
    require('(NEEDED)' not in info, f'{name}: shared dependency')
    require(not re.search(r'\bUND\s+\S+', info), f'{name}: unresolved dynamic symbol')


    symbols = subprocess.check_output(['nm', '--defined-only', str(path)], text=True)
    require(re.search(r' T _start$', symbols, re.M), f'{name}: missing _start')
    require('__libc_start_main' not in symbols and '__libc_init_first' not in symbols, f'{name}: libc startup')
    stack = [line.split() for line in info.splitlines() if line.lstrip().startswith('GNU_STACK ')]
    require(len(stack) == 1 and stack[0][-2] == 'RW', f'{name}: missing or executable stack')
    require(re.search(r' [Tt] bf_entry$', symbols, re.M), f'{name}: missing entry point')
    if not minimal:
        required = ['malloc', 'bf_cas']
        if name in ('net_demo', 'recovery_demo'):
            # On Linux std.os.send uses send(2) and std.os.recv uses read(2).
            required += ['syscall', 'epoll_ctl', 'epoll_wait', 'eventfd', 'bind', 'send', 'read']
        if name == 'net_demo':
            required += ['sendto', 'recvfrom']
        if name in ('fixed_demo', 'ringnet_demo', 'hardware_demo'):
            required += ['syscall']
        if name == 'mmsg_demo':
            required += ['sendmmsg', 'recvmmsg']
        if name in ('events_demo', 'lifecycle_demo'):
            required += ['epoll_create1', 'epoll_ctl', 'epoll_wait', 'timerfd_create', 'timerfd_settime', 'eventfd']
        if name == 'lifecycle_demo':
            required += ['socketpair']
        if name == 'offload_demo':
            required += ['sendmsg', 'recvmsg', 'setsockopt']
        if name in ('relay_demo', 'scale_demo'):
            required += ['epoll_create1', 'epoll_ctl', 'epoll_wait', 'eventfd']
        if name == 'relay_demo':
            required += ['sendmmsg', 'recvmmsg']
        if name in ('numa_demo', 'asyncio_demo', 'soak_demo'):
            required += ['syscall']
        if name == 'asyncio_demo':
            required += ['pipe2', 'write']
            inspect_ring(path)
        if name == 'soak_demo':
            required += ['memfd_create', 'pread']
            # This consumer specializes and inlines the write submission.
            inspect_ring(path, check_submit=False)
        for method in required:
            require(re.search(r' [Tt] ' + method + '$', symbols, re.M), f'{name}: missing host {method}')
    require(re.search(r' [Tt] bf_syscall6$', symbols, re.M), f'{name}: missing Linux entry')
    require('bf_export_' not in symbols, f'{name}: unexpected prefixed symbol')
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inspect_map(name, path, standalone):
    require(path.is_file(), f'Missing {path}')
    expected = 'start.o' if standalone else 'bfhost.o'
    inputs = []
    archives = []
    with path.open() as log:
        for line in log:
            if not line.startswith('LOAD '):
                continue
            base = Path(line[5:].strip()).name
            inputs.append(base)
            if base == expected:
                continue
            if standalone:
                allowed = re.fullmatch(r'(?:low\.o|metadata\.ll\.o|\d+-shard_\d+\.ll\.o)', base)
            elif re.fullmatch(r'libblood_std-[0-9a-f]{64}\.a',base):
                archives.append(base)
                continue
            else:
                allowed = re.fullmatch(r'o[0-9a-f]{64}\.o|\.blood-link-[a-f0-9-]+\.tmp\.rosetta\.o', base)
            require(allowed, f'{name}: unrecognized linker input {base}')
    require(inputs.count(expected) == 1, f'{name}: missing or duplicate {expected}')
    if standalone:
        require(any('shard_' in x for x in inputs), f'{name}: missing application input')
        require(inputs.count('low.o') == 1 and inputs.count('metadata.ll.o') == 1,
                f'{name}: missing or duplicate ABI or trap metadata input')
    else:
        require(any(re.fullmatch('o[0-9a-f]{64}[.]o', x) for x in inputs), f'{name}: missing application input')
        require(len(archives) == 1, f'{name}: unexpected Blood standard library inputs')
    return dict(entry_object=expected, link_inputs=len(inputs), archives=sorted(archives))


def audit(work, minimal, hosted):
    results = {}
    for direct, files in [(True, minimal), (False, hosted)]:
        for file in files:
            name = file.name
            require(name not in results, f'Duplicate basename {name}')
            digest = inspect_elf(file.resolve(), direct)
            inputs = inspect_map(name, work / 'linkmaps' / (name + '.map'), direct)
            results[name] = dict(sha256=digest, interpreter=None, needed=[],
                                 executable_stack=False, **inputs)
    require(results, 'Supply at least one program')
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--minimal', type=Path, nargs='+', default=[])
    parser.add_argument('--hosted', type=Path, nargs='+', default=[])
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    results = audit(args.work, args.minimal, args.hosted)
    if args.report:
        args.report.write_text(json.dumps(results, indent=2, sort_keys=True) + '\n')
    print(f'PASS {len(results)} Linux x86-64 executable and link map pairs')


if __name__ == '__main__':
    main()
