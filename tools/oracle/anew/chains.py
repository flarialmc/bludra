#!/usr/bin/env python3
"""chains.py [COUNT=4000] [SEED=1]: comparisons of one value with constants, as pkg/anew/chains.blood makes a `switch` of them: does every value go where the machine code
goes? Makes trees of 2 to 6 comparisons of a number of 1, 2, 4 or 8 bytes, with something added to it or taken off, with a sign and without; $TMP/anew writes C of them.
Of a byte all 256 values are tried, of the others those around every constant, around 0 and at both ends. What is added to a byte goes through all 256 numbers in turn.
Prints totals, and the smallest that is different. PROG=FILE is another program. Exit status 1 if there is one."""
import os, random, re, struct, subprocess, sys
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'graphs.py')).read().replace('\nmain()\n', '\n')
def reader(bits):
    """The C of graphs.py, for numbers of 32 or 64 bits, whose variables take the size and the sign of their type."""
    s = src
    def put(a, b):
        nonlocal s; assert a in s, a; s = s.replace(a, b)
    put("p.take(); k = p.take(); p.take(':')", "p.take(); neg = p.peek() == '-' and p.take(); k = p.take(); k = -k if neg else k; p.take(':')")
    put("n = SHORT.get(x[1], 32)", "n = SHORT.get(x[1], BITS if '64' in x[1] or x[1].endswith('*') else 32)")
    if bits == 64: s = s.replace('0xffffffff', '0xffffffffffffffff').replace('0x80000000', '0x8000000000000000').replace("x[1] <= 0x7fffffff", "x[1] <= 0x7fffffffffffffff")
    d = {'__name__': 'graphs', 'BITS': bits}; exec(compile(s, 'graphs.py', 'exec'), d); d['SIGNS'].add('char'); return d
HOW = {4: lambda a, b, s: a == b, 5: lambda a, b, s: a != b, 2: lambda a, b, s: a < b, 6: lambda a, b, s: a <= b, 7: lambda a, b, s: a > b, 3: lambda a, b, s: a >= b,
       12: lambda a, b, s: s(a) < s(b), 14: lambda a, b, s: s(a) <= s(b), 15: lambda a, b, s: s(a) > s(b), 13: lambda a, b, s: s(a) >= s(b)}
def make(r, k):
    size = r.choice([1, 1, 1, 2, 4, 4, 8]); mask = (1 << 8 * size) - 1; add = k & 0xff if size == 1 else r.choice([0, 0, 1, 2, 5, -1, -2, -7, 0x7f, -0x80, r.randrange(-128, 128)]) & mask
    if r.random() < 0.15: add = 0
    # Constants close to each other, somewhere: around 0, at an end, or around what is added.
    at = r.choice([0, 0, mask, mask >> 1, add, -add & mask, r.randrange(256) if size == 1 else r.randrange(100)]); m = r.randint(2, 6)
    tests = [(r.choice([4, 4, 4, 5, 2, 6, 7, 3, 12, 14, 15, 13]), (at + r.randrange(-6, 7)) & mask) for _ in range(m)]
    if size == 8: tests = [(c, v if v < 1 << 31 or v >= (1 << 64) - (1 << 31) else (v & 0x7fffffff)) for c, v in tests]
    ways = [r.randrange(20, 20 + r.randint(3, 7)) for _ in range(m + 1)]                                          # what test i gives if it holds; the last one: if none does
    return size, add, tests, ways
def code(size, add, tests, ways):
    c = bytearray(); fix = []; load = {1: [0x0f, 0xb6, 0x05], 2: [0x0f, 0xb7, 0x05], 4: [0x8b, 0x05], 8: [0x48, 0x8b, 0x05]}[size]; c += bytes(load); c += struct.pack('<i', 0x20800 - 0x1000 - len(c) - 4)
    pre = {1: [], 2: [0x66], 4: [], 8: [0x48]}[size]
    def op(n, v):
        s = v - (1 << 8 * size) if v >> (8 * size - 1) else v
        if size == 1: c.extend([0x04 | n << 3, v])
        elif size == 2: c.extend([0x66, 0x05 | n << 3]); c.extend(struct.pack('<H', v))
        else: c.extend(pre + [0x05 | n << 3]); c.extend(struct.pack('<i', s))
    if add: op(0, add)
    for i, (h, v) in enumerate(tests): op(7, v); c.extend([0x0f, 0x80 | h]); fix.append((len(c), i)); c.extend(b'\0\0\0\0')
    where = {}
    for i in [len(tests)] + list(range(len(tests))): where[i] = len(c); c.extend(b'\xb8' + struct.pack('<I', ways[i]) + b'\xc3')
    for p, i in fix: c[p:p + 4] = struct.pack('<i', where[i] - p - 4)
    return bytes(c).hex()
def values(size, add, tests):
    mask = (1 << 8 * size) - 1
    if size == 1: return range(256)
    s = set()
    for at in [0, mask, mask >> 1, add, -add] + [v - add for _, v in tests] + [v for _, v in tests]:
        for d in range(-3, 4): s.add((at + d) & mask)
    return sorted(s)
def goes(x, size, add, tests, ways):
    mask = (1 << 8 * size) - 1; sign = lambda v: v - (1 << 8 * size) if v >> (8 * size - 1) else v; y = (x + add) & mask
    for (h, v), w in zip(tests, ways):
        if HOW[h](y, v, sign): return w
    return ways[-1]
def main():
    a = [int(x) for x in sys.argv[1:]] + [4000, 1][len(sys.argv) - 1:]; r = random.Random(a[1]); made = [make(r, k) for k in range(a[0])]; prog = os.environ.get('PROG', os.environ.get('TMP', '/tmp') + '/anew')
    out = subprocess.run([prog, '-', '-', '-', 'graphs'], input='\n'.join(code(*x) for x in made) + '\n', capture_output=True, text=True, timeout=100).stdout; out = re.split(r'(?m)^@', out)[1:]
    read = {32: reader(32), 64: reader(64)}; bad = []; tried = switches = refused = strange = 0
    for x, text in zip(made, out):
        head, text = text.split('\n', 1)
        if head: refused += 1; continue
        d = read[64 if x[0] == 8 else 32]; m = re.match(r'[^(]*\((?:(\w+) \*?a1, (\w+) \*?a2)?[^)]*\) ', text); switches += 'switch (' in text
        try:
            tree = d['Reader'](text[m.end():]).block(); why = []
            # The text does not say whether a variable of the program has a sign: one of the two has to be right for all values.
            for t in ('raw64', {1: 'i8', 2: 'i16', 4: 'int', 8: 'i64'}[x[0]]):
                wrong = None
                for v in values(*x[:3]):
                    seen = v - (1 << 8 * x[0]) if t != 'raw64' and v >> (8 * x[0] - 1) else v
                    w = d['World'](0, 50); w.load = lambda k, v=seen: v & (0xffffffffffffffff if x[0] == 8 else 0xffffffff); c = d['C'](tree, w, {'a1': 0, 'a2': 0}, {'g': t}); c.run(tree, None); tried += 1
                    if w.seen[-1][1] != goes(v, *x): wrong = f'value {v:#x}: the machine gives {goes(v, *x):#x}, the C {w.seen[-1]}'; break
                why.append(wrong)
                if not wrong: break
            if all(why): bad.append((len(x[2]), why[0], x, text))
        except (d['Bad'], KeyError, TypeError) as e: strange += 1; os.environ.get('SHOW') and print('not read:', e, '\n' + text)
    bad.sort(key=lambda y: y[0]); [print(f'BAD {y[1]}\n  {y[2]}\n{y[3]}') for y in bad[:1]]
    print(f'functions {len(out)} of {a[0]}, switches {switches}, values {tried}, different {len(bad)}, refused {refused}, not read {strange}'); sys.exit(len(out) < a[0] or bool(bad))
if __name__ == '__main__': main()
