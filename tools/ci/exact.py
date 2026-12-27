#!/usr/bin/env python3
"""exact.py part ORIGINAL OURS GHIDRA PROGRAM PART PARTS

Compare C from native Ghidra and the standalone port by byte length and hash
for one partition of the x86-64 Windows exception table. The port loads the
program directly. The indexed `gb c --exact` also supplies application types
and program symbols. Native Ghidra runs each function in a fresh process
because its C can depend on previous functions. Print findings and totals.

exact.py tell PROGRAM PARTS LIST FILE...

Summarize the partitions in Markdown and write findings to LIST. Exit 1 for
differences or port failures, or 3 for missing parts or reference results.
"""
from pathlib import Path
import collections, concurrent.futures, os, resource, struct, subprocess, sys, tempfile, threading
CHUNK = 100; LIMIT = 300           # functions for one process; seconds for one function
EMPTY = ['0', 'cbf29ce484222325']   # no C at all: the original gave up
def functions(name):
    d = open(name, 'rb').read(); u = lambda f, at: struct.unpack_from('<' + f, d, at)
    pe = u('I', 60)[0]; tab = pe + 24 + u('H', pe + 20)[0]; sects = [u('IIII', tab + 40 * i + 8) for i in range(u('H', pe + 6)[0])]
    at = lambda rva: next(raw + rva - r for v, r, n, raw in sects if r <= rva < r + n)
    pd, size = u('II', pe + 24 + 112 + 24); pd = at(pd); rows = [u('III', pd + i) for i in range(0, size // 12 * 12, 12)]
    return sorted({f'{b:x}' for b, e, w in rows if b and not (d[at(w & ~1)] >> 3) & 4}, key=lambda x: int(x, 16))
MEMORY = os.sysconf('SC_PHYS_PAGES') * os.sysconf('SC_PAGE_SIZE')
# The compiler can reserve more address space than it touches. Only the
# engine retry runs alone under a wider address limit. Watch physical memory
# independently and retain the original limit when monitoring is unavailable.
GIB = 1024**3
RESERVE = 3 * GIB // 2
REFERENCE_RETRY = 1500


def available(proc=Path('/proc'), group=Path('/sys/fs/cgroup')):
    try:
        host = next(int(line.split()[1]) * 1024 for line in (proc/'meminfo').read_text().splitlines()
                    if line.startswith('MemAvailable:'))
        if (group/'memory.max').exists():
            maximum = (group/'memory.max').read_text().strip()
            if maximum != 'max':
                return min(host, int(maximum) - int((group/'memory.current').read_text()))
        return host
    except (StopIteration, OSError, ValueError, IndexError):
        return None


def limits(given, share):
    ordinary = int(MEMORY * (share or 0.9 / os.cpu_count()))
    seconds = REFERENCE_RETRY if share and given else LIMIT
    if not given and share and ordinary < 32 * GIB and (available() or 0) > RESERVE:
        return 32 * GIB, seconds, True
    return ordinary, seconds, False


def monitor(proc, done):
    while not done.wait(0.2):
        if (available() or 0) <= RESERVE:
            proc.kill()
            return


def ask(command, items, given, share=None, **more):
    """Return one answer per address, restarting at the next item after a failure."""
    said, left = {}, list(items)
    most, seconds, watch = limits(given, share)
    hard = resource.getrlimit(resource.RLIMIT_AS)[1]
    if hard != resource.RLIM_INFINITY:
        most = min(most, hard)
    def limit():
        resource.setrlimit(resource.RLIMIT_AS, (most, most))
    while left:
        with tempfile.NamedTemporaryFile('w') as f:
            f.write('\n'.join(left) + '\n')
            f.flush()
            with open(f.name) as src, subprocess.Popen(
                    command + (['@' + f.name, '0', 'fresh'] if given else []),
                    stdin=subprocess.DEVNULL if given else src, stdout=subprocess.PIPE,
                    stderr=subprocess.DEVNULL, text=True, preexec_fn=limit,
                    env={**os.environ, 'LIMIT': str(seconds), **more}) as p:
                done = threading.Event()
                if watch:
                    guard = threading.Thread(target=monitor, args=(p, done))
                    guard.start()
                late = threading.Event()
                def stop():
                    late.set()
                    p.kill()
                clock = threading.Timer(seconds + 60, stop)
                clock.start()
                try:
                    for line in p.stdout:
                        words = line.split()
                        if words and left and words[0] == left[0]:
                            said[left.pop(0)] = words[1:]
                            clock.cancel()
                            clock = threading.Timer(seconds + 60, stop)
                            clock.start()
                    p.wait()
                finally:
                    clock.cancel()
                    done.set()
                    if watch:
                        guard.join()
        if left:
            said[left.pop(0)] = ['late'] if late.is_set() else ['died', str(p.returncode)]
    return said


MALLOCS = ['glibc.malloc.' + v for v in ('tcache_max=0', 'tcache_count=0', 'tcache_count=0:glibc.malloc.mxfast=0', 'mxfast=0', 'tcache_count=1', 'top_pad=1000000')]
def judge(o, m):
    for row, extras in ((o, ('died', 'late')), (m, ('died', 'late', 'failed'))):
        if row and row[0] in extras: continue
        if len(row) != 5 or not all(x.isdigit() for x in row[:4]) or not 1 <= len(row[4]) <= 16 or any(c not in '0123456789abcdef' for c in row[4]):
            raise ValueError('incomplete or invalid answer')
    # Loss of the reference must never hide a crash or timeout of the engine.
    if m[0] in ('died', 'late'): return m[0]
    if not o[0].isdigit(): return 'none'
    if o[3:5] == EMPTY: return 'neither' if m[0] == 'failed' else 'differ'
    return m[0] if not m[0].isdigit() else 'equal' if o[3:5] == m[3:5] else 'differ'
def part(original, ours, ghidra, program, k, n):
    todo = functions(program)[int(k)::int(n)]; chunks = [todo[i:i + CHUNK] for i in range(0, len(todo), CHUNK)]; count = collections.Counter(); a = {}; b = {}
    with concurrent.futures.ThreadPoolExecutor(os.cpu_count()) as pool:
        x = [pool.submit(ask, [original, ghidra, program], c, True) for c in chunks]; y = [pool.submit(ask, [ours, ghidra, program], c, False) for c in chunks]
        for r in x: a.update(r.result())
        for r in y: b.update(r.result())
    for f in todo:
        kind = judge(a[f], b[f])
        # One that found no end or no memory beside others has the machine for itself.
        if not a[f][0].isdigit(): a.update(ask([original, ghidra, program], [f], True, 0.85)); kind = judge(a[f], b[f])
        if b[f][0] in ('died', 'late'): b.update(ask([ours, ghidra, program], [f], False, 0.85)); kind = judge(a[f], b[f])
        # The original compares addresses of objects in a few places, so that its C can depend on what malloc returns: another malloc, another answer.
        if kind == 'differ' and any(judge(ask([original, ghidra, program], [f], True, 0.85, GLIBC_TUNABLES=v)[f], b[f]) == 'equal' for v in MALLOCS): kind = 'either'
        count[kind] += 1
        if kind not in ('equal', 'neither'):
            if not a[f][0].isdigit(): print('not', f, kind, 'original', *a[f][:20], 'engine', *b[f][:20])
            else: print('not', f, kind, *b[f][:20])
    print('part', k, 'of', n)
    print('sums', len(todo), *(f'{k}={v}' for k, v in sorted(count.items())))
NAMES = [('equal', 'Matching C'), ('either', 'Matches Ghidra with alternate allocator settings'),
         ('neither', 'Neither decompiler produced C'), ('none', 'No Ghidra reference result'),
         ('differ', 'Different C'), ('failed', 'Only Ghidra produced C'),
         ('died', 'Port exited without a result'), ('late', 'Port timed out')]
def tell(program, parts, out, names):
    total = collections.Counter(); functions = whole = 0; bad = []
    seen = set()
    for name in names:
        with open(name) as file: lines = file.read().splitlines()
        if len(lines) < 2 or not lines[-1].startswith('sums '): continue
        header = lines[-2].split()
        if (len(header) != 4 or header[0] != 'part' or header[2] != 'of' or
                int(header[3]) != int(parts) or not 0 <= int(header[1]) < int(parts)):
            raise ValueError('invalid part header')
        index = int(header[1])
        if index in seen: raise ValueError('duplicate part')
        seen.add(index)
        w = lines[-1].split()
        counts = {}
        for x in w[2:]:
            k, v = x.split('=')
            if k in counts or k not in dict(NAMES) or not v.isdigit():
                raise ValueError('invalid result category or count')
            counts[k] = int(v)
        rows = [l.split(' ', 1)[1] for l in lines[:-2] if l.startswith('not ')]
        expected = {k:v for k,v in counts.items() if k not in ('equal','neither') and v}
        if sum(counts.values()) != int(w[1]) or collections.Counter(r.split()[1] for r in rows) != expected:
            raise ValueError('inconsistent part counts')
        whole += 1
        functions += int(w[1])
        total.update(counts)
        bad.extend(rows)
    print(f'| {program} (standalone port and native Ghidra) | Functions |\n|---|---|\n| All | {functions:,} |')
    for k, t in NAMES:
        if total[k]: print(f'| {t} | {total[k]:,} |')
    bad.sort(key=lambda l: int(l.split()[0], 16))
    with open(out, 'w') as file: file.writelines(l + '\n' for l in bad)
    if whole != int(parts) or not functions: print(f'\n{whole} of {parts} parts came to their end'); return 3
    if any(total[k] for k in ('differ', 'failed', 'died', 'late')): return 1
    return 3 if total['none'] else 0
if __name__ == '__main__': sys.exit(part(*sys.argv[2:]) if sys.argv[1] == 'part' else tell(*sys.argv[2:5], sys.argv[5:]))
