#!/usr/bin/env python3
"""exact.py part ORIGINAL OURS GHIDRA PROGRAM PART PARTS: the C of every function of a Windows program for x86-64, from Ghidra's own decompiler and from ours (exact.sh), held
against each other by length and hash. For the original each function has a process of its own, for its C can depend on what it did before. One part of all functions; a
line for each that is not equal, then the sums.
exact.py tell PROGRAM PARTS LIST FILE...: adds up what the parts printed, in Markdown; the addresses go into LIST. Exit status 1 if anything is not equal, 3 if a part is missing."""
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
def ask(command, items, given, share=None, **more):
    """What a program says of each address: the words after it. It is started again after a function at which it ends or takes too long.
    It may have `share` of the memory; `more` goes into its environment."""
    said, left = {}, list(items); most = int(MEMORY * (share or 0.9 / os.cpu_count())); limit = lambda: resource.setrlimit(resource.RLIMIT_AS, (most, most))
    while left:
        with tempfile.NamedTemporaryFile('w') as f:
            f.write('\n'.join(left) + '\n'); f.flush()
            p = subprocess.Popen(command + (['@' + f.name, '0', 'fresh'] if given else []), stdin=subprocess.DEVNULL if given else open(f.name), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
                                 env={**os.environ, 'LIMIT': str(LIMIT), **more}, preexec_fn=limit)
            late = []; stop = lambda: (late.append(1), p.kill()); wait = LIMIT + 60; clock = threading.Timer(wait, stop); clock.start()
            for l in p.stdout:
                w = l.split()
                if w and left and w[0] == left[0]: said[left.pop(0)] = w[1:]; clock.cancel(); clock = threading.Timer(wait, stop); clock.start()
            clock.cancel(); p.wait()
        if left: said[left.pop(0)] = ['late'] if late else ['died', str(p.returncode)]
    return said
MALLOCS = ['glibc.malloc.' + v for v in ('tcache_max=0', 'tcache_count=0', 'tcache_count=0:glibc.malloc.mxfast=0', 'mxfast=0', 'tcache_count=1', 'top_pad=1000000')]
def judge(o, m):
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
        if kind not in ('equal', 'neither'): print('not', f, kind, *(a[f] if kind == 'none' else b[f])[:20])
    print('sums', len(todo), *(f'{k}={v}' for k, v in sorted(count.items())))
NAMES = [('equal', 'The same C'), ('either', 'One of the two that the original makes, as malloc wants it'), ('neither', 'Neither makes C of it'), ('none', 'Not compared: the original gave no answer in time'), ('differ', 'Another C'), ('failed', 'Only ours makes no C'),
         ('died', 'Ours broke off'), ('late', 'Ours took too long')]
def tell(program, parts, out, names):
    total = collections.Counter(); functions = whole = 0; bad = []
    for name in names:
        lines = open(name).read().splitlines()
        if not lines or not lines[-1].startswith('sums '): continue
        whole += 1; w = lines[-1].split(); functions += int(w[1]); bad += [l.split(' ', 1)[1] for l in lines if l.startswith('not ')]
        for x in w[2:]: k, v = x.split('='); total[k] += int(v)
    print(f'| {program} | Functions |\n|---|---|\n| All | {functions:,} |')
    for k, t in NAMES:
        if total[k]: print(f'| {t} | {total[k]:,} |')
    bad.sort(key=lambda l: int(l.split()[0], 16)); open(out, 'w').writelines(l + '\n' for l in bad)
    if whole != int(parts) or not functions: print(f'\n{whole} of {parts} parts came to their end'); return 3
    return 1 if functions - total['equal'] - total['either'] - total['neither'] - total['none'] else 0
if __name__ == '__main__': sys.exit(part(*sys.argv[2:]) if sys.argv[1] == 'part' else tell(*sys.argv[2:5], sys.argv[5:]))
