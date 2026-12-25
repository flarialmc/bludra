#!/usr/bin/env python3
"""before.py choose PROGRAM OLD NEW MOST WORSE: which functions before.sh judges, from two files of `anew ... shapes`: those whose C is another now. What the files
themselves show goes into WORSE: functions that are lost, or no C any more. before.py tell PROGRAM WORSE [JUDGED [BASE]]: what is worse, that is
wrong in JUDGED and not in BASE, which is the same functions with the engine without the change. before.py asked JUDGED [LIST]: which those are, if every function of LIST has been looked at. Exit status 1 if
something is worse.
If more than MOST have changed, they are drawn so that every way in which a line has changed is seen in some function: the rare ways first, small functions first."""
import collections, os, re, sys

def read(path):
    d = {}
    for l in open(path):
        r, _, rest = l.rstrip('\n').partition(' '); d[r] = rest
    if not d: sys.exit(f'{path}: empty')
    return d
def split(x): f = x.split(' '); return int(f[0]), f[1], f[2:]

def changed(old, new):
    """RVA: (size, ways): a way is a shape of a line that is only there now, or was only there before."""
    r = {}
    for k, x in new.items():
        y = old.get(k)
        if x == y: continue
        n, t, s = split(x)
        if t in '-!': continue
        ways = [] if y is None else split(y)
        r[k] = (n, ['new'] if y is None or ways[1] in '-!' else ['+' + z for z in set(s) - set(ways[2])] + ['-' + z for z in set(ways[2]) - set(s)] or ['names'])
    return r

def draw(ch, most):
    if len(ch) <= most: return list(ch)
    n = collections.Counter(w for _, ws in ch.values() for w in ws); by = collections.defaultdict(list)
    for k, (size, ws) in ch.items():
        for w in ws: by[w].append((size, k))
    taken = {}; seen = collections.Counter()
    # A way that only one function has is mostly just another expression: half of the room is for those that several share, each three times.
    for few, share in ((lambda c: c > 1, most // 2), (lambda c: True, most * 3 // 4)):
        for w in sorted((w for w in n if few(n[w])), key=lambda w: (n[w], w)):
            if len(taken) >= share: break
            for size, k in sorted(by[w])[:3]:
                if seen[w] >= 3 or len(taken) >= share: break
                if k not in taken:
                    taken[k] = 1
                    for v in ch[k][1]: seen[v] += 1
    # The rest evenly, by address.
    rest = sorted((k for k in ch if k not in taken), key=lambda k: int(k, 16)); step = max(1, len(rest) // max(1, most - len(taken)))
    return list(taken) + rest[::step][:most - len(taken)]

def choose(program, old, new, most, worse):
    a, b = read(old), read(new); ch = changed(a, b); l = draw(ch, int(most)); print('\n'.join(l))
    print(f'{program}: the C of {len(ch):,} of {len(b):,} functions is another; {len(l):,} are judged', file=sys.stderr)
    with open(worse, 'w') as f:
        for k, x in b.items():
            n, t, s = split(x); o = split(a[k])[1] if k in a else None
            if t == '!' and o != '!': f.write(f'  {k} is no C any more: {" ".join(s)}\n')
            elif t == '-' and o not in ('-', '!', None): f.write(f'  {k} is LOST: {" ".join(s)}\n')
    return 0

def judged(path, given=None):
    """What a run of `anew ... prove` says, and of how many functions. It ends the program if that did not come to its last line, or has not looked at each that was GIVEN."""
    r = {}; done = None; asked = None; end = None
    for l in open(path, errors='replace'):
        m = re.match(r'functions (\d+), done (\d+)', l)
        if m: asked, done = (asked or 0) + int(m[1]), (done or 0) + int(m[2])          # several parts, one after the other
        if l.startswith('END: '): end = l.strip()
        m = re.match(r'([0-9a-f]+) (wrong|undecided) (\S+?):? (.*)', l)
        if m and m[3] != 'nothing-compared': r[m[1]] = f'{m[2]} {m[3]} {m[4][:200]}'
    # An older one has no line `END`, but says how many it was given, and that behind the last function.
    m = re.fullmatch(r'END: given (\d+), judged (\d+), not judged (\d+)', end or '')
    if done is None or end and (not m or int(m[2]) + int(m[3]) != int(m[1])): sys.exit(f'{path}: broke off{": " + end if end else ""}')
    if m: asked = int(m[1])
    if given is not None and asked != given: sys.exit(f'{path}: {given} functions were to be judged, and it has looked at {asked}')
    return r, done
def count(path): return sum(1 for l in open(path) if l.strip())
def asked(path, given=None): sys.stdout.write(''.join(x + '\n' for x in judged(path, given and count(given))[0])); return 0          # none: an empty file, or every function of the program is judged
def tell(program, worse, mine=None, base=None):
    lines = open(worse).read(); print(lines, end=''); bad = lines.count('\n'); done = 0; had = []
    if mine:
        now, done = judged(mine); was = judged(base)[0] if base else {}
        for k, x in now.items():
            if k in was: had.append(k)
            else: bad += 1; print(f'  {k} {x}')
    print(f'{program}: {done:,} judged, {bad} worse' + (f'; wrong without your change too: {" ".join(had[:8])}{" ..." if len(had) > 8 else ""}' if had else ''))
    return 1 if bad else 0
sys.exit({'choose': choose, 'asked': asked, 'tell': tell}[sys.argv[1]](*sys.argv[2:]))
