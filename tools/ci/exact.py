#!/usr/bin/env python3
"""exact.py part ORIGINAL OURS GHIDRA PROGRAM PART PARTS: the C of every function of a Windows program for x86-64, from Ghidra's own decompiler and from ours (exact.sh), held
against each other by length and hash. For the original each function has a process of its own, for its C can depend on what it did before. One part of all functions; a
line for each that is not equal, then the sums.
exact.py tell PROGRAM PARTS LIST FILE...: adds up what the parts printed, in Markdown; the addresses go into LIST. Exit status 1 if anything is not equal, 3 if a part is missing."""
import collections, concurrent.futures, os, struct, subprocess, sys, tempfile, threading
CHUNK = 100; LIMIT = 300           # functions for one process; seconds for one function
EMPTY = ['0', 'cbf29ce484222325']   # no C at all: the original gave up
def functions(name):
    d = open(name, 'rb').read(); u = lambda f, at: struct.unpack_from('<' + f, d, at)
    pe = u('I', 60)[0]; tab = pe + 24 + u('H', pe + 20)[0]; sects = [u('IIII', tab + 40 * i + 8) for i in range(u('H', pe + 6)[0])]
    at = lambda rva: next(raw + rva - r for v, r, n, raw in sects if r <= rva < r + n)
    pd, size = u('II', pe + 24 + 112 + 24); pd = at(pd); rows = [u('III', pd + i) for i in range(0, size // 12 * 12, 12)]
    return sorted({f'{b:x}' for b, e, w in rows if b and not (d[at(w & ~1)] >> 3) & 4}, key=lambda x: int(x, 16))
def ask(command, items, given):
    """What a program says of each address: the words after it. It is started again after a function at which it ends or takes too long."""
    said, left = {}, list(items)
    while left:
        with tempfile.NamedTemporaryFile('w') as f:
            f.write('\n'.join(left) + '\n'); f.flush()
            p = subprocess.Popen(command + (['@' + f.name, '0', 'fresh'] if given else []), stdin=subprocess.DEVNULL if given else open(f.name), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
                                 env={**os.environ, 'LIMIT': str(LIMIT)})
            late = []; stop = lambda: (late.append(1), p.kill()); wait = LIMIT + 60; clock = threading.Timer(wait, stop); clock.start()
            for l in p.stdout:
                w = l.split()
                if w and left and w[0] == left[0]: said[left.pop(0)] = w[1:]; clock.cancel(); clock = threading.Timer(wait, stop); clock.start()
            clock.cancel(); p.wait()
        if left: said[left.pop(0)] = ['late'] if late else ['died', str(p.returncode)]
    return said
def part(original, ours, ghidra, program, k, n):
    todo = functions(program)[int(k)::int(n)]; chunks = [todo[i:i + CHUNK] for i in range(0, len(todo), CHUNK)]; count = collections.Counter()
    with concurrent.futures.ThreadPoolExecutor(os.cpu_count()) as pool:
        a = [pool.submit(ask, [original, ghidra, program], c, True) for c in chunks]; b = [pool.submit(ask, [ours, ghidra, program], c, False) for c in chunks]
        for x, y in zip(a, b):
            x, y = x.result(), y.result()
            for f in x:
                o, m = x[f], y[f]
                if not o[0].isdigit(): kind = 'none'
                elif o[3:5] == EMPTY: kind = 'neither' if m[0] == 'failed' else 'differ'
                elif not m[0].isdigit(): kind = m[0]
                else: kind = 'equal' if o[3:5] == m[3:5] else 'differ'
                count[kind] += 1
                if kind not in ('equal', 'neither'): print('not', f, kind, *(o if kind == 'none' else m)[:20])
    print('sums', len(todo), *(f'{k}={v}' for k, v in sorted(count.items())))
NAMES = [('equal', 'The same C'), ('neither', 'Neither makes C of it'), ('none', 'Not compared: the original gave no answer in time'), ('differ', 'Another C'), ('failed', 'Only ours makes no C'),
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
    return 1 if functions - total['equal'] - total['neither'] - total['none'] else 0
if __name__ == '__main__': sys.exit(part(*sys.argv[2:]) if sys.argv[1] == 'part' else tell(*sys.argv[2:5], sys.argv[5:]))
