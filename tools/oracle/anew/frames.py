"""frames.py FILE...: adds up what `anew frames` says of programs with their PDB, frames.blood: does what is only written in the frame belong to what lies below it, whose address a call gets?
A file for each program. right: one variable of the PDB holds both, wholly. wrong: it holds only one of them, or the first ends before the other. not said: the PDB has no variable there."""
import os, sys
from collections import Counter, defaultdict

def read(path):
    for line in open(path, encoding='utf-8', errors='replace'):
        if not line.startswith('silent '): continue
        c = [x.strip() for x in line.rstrip('\n').split(' | ')]
        if len(c) != 8: continue
        off, size, ty, zero, puts = c[1].split()
        below, room, used, kind, many = c[2].split()
        between, silent = map(int, c[3].split())
        before, after, call, target, place = c[4].split()
        spot = lambda t: t if t in '?-' else (int(t.split()[0]), int(t.split()[1]), t.split(' ', 2)[2])
        yield dict(rva=c[0].split()[1], off=int(off), size=int(size), ty=int(ty), zero=zero == 'true', puts=int(puts), below=int(below), room=int(room), used=int(used), kind=int(kind), many=many == 'true',
                   between=between, silent=silent, before=int(before), after=int(after), target=target, mine=spot(c[5]), theirs=spot(c[6]), spots=int(c[7]))

def verdict(x):
    a, b = x['mine'], x['theirs']
    if a == '?' : return 'not said'
    if a != '-': return 'wrong' if a[0] > x['below'] else 'right' if x['off'] + x['size'] <= a[0] + a[1] else 'wrong'
    if b != '-': return 'wrong'
    return 'not said'
def cause(x):
    a, b = x['mine'], x['theirs']
    if a != '-': return 'a variable of its own' if a[0] == x['off'] else 'in another variable' if a[0] > x['below'] else 'reaches beyond it'
    return 'nameless, behind the end'

def table(name, rows, key):
    t = defaultdict(Counter)
    for x in rows: t[key(x)][verdict(x)] += 1
    print(f'\n| {name} | all | right | wrong | not said | right of those said |\n|---|---:|---:|---:|---:|---:|')
    for k, c in sorted(t.items(), key=lambda y: str(y[0])):
        said = c['right'] + c['wrong']
        print(f"| {k} | {sum(c.values()):,} | {c['right']:,} | {c['wrong']:,} | {c['not said']:,} | {100 * c['right'] / said:.1f}% |" if said else f"| {k} | {sum(c.values()):,} | 0 | 0 | {c['not said']:,} | - |")
def shape(x):
    if x['used'] == 0: return 'only its address is used'
    if x['kind'] and not x['many']: return 'one variable with a type'
    return 'array with a type' if x['kind'] else 'bytes'
def steps(n, at): return next((f'to {k}' for k in at if n <= k), f'more than {at[-1]}')

def main():
    for f in sys.argv[1:]:
        rows = list(read(f)); print(f'\n## {os.path.basename(f)}\n')
        for line in open(f, encoding='utf-8', errors='replace'):
            if line.startswith('all functions'): print(line.strip() + '  ')
        table('all', rows, lambda x: 'all')
        table('address given', rows, lambda x: 'behind the first write' if x['after'] else 'only before')
        late = [x for x in rows if x['after']]
        table('what lies below', late, shape)
        near = [x for x in late if x['between'] == x['silent']]
        table('between them', late, lambda x: 'nothing' if x['between'] == 0 else 'only such as are only written' if x['between'] == x['silent'] else 'something else')
        table('nothing else between: what lies below', near, shape)
        table('nothing else between: distance from its start', near, lambda x: steps(x['off'] - x['below'], (8, 16, 32, 64, 128, 256)))
        table('nothing else between: bytes nobody uses in front', near, lambda x: steps(x['off'] - x['below'] - x['used'], (0, 4, 8, 16, 32, 64)))
        table('nothing else between: address also given before', near, lambda x: 'yes' if x['before'] else 'no')
        table('nothing else between: size', near, lambda x: x['size'] if x['size'] <= 16 else 'more')
        table('nothing else between: written with', near, lambda x: 'always 0' if x['zero'] else 'something else')
        bad = [x for x in near if verdict(x) == 'wrong']
        print('\nThe wrong ones, nothing else between: ' + ', '.join(f'{n:,} {k}' for k, n in Counter(map(cause, bad)).most_common()) + '  ')
        for k, n in Counter((x['mine'] if x['mine'] == '-' else x['mine'][2], x['theirs'] if x['theirs'] in ('-', '?') else x['theirs'][2]) for x in bad).most_common(25): print(f'{n} `{k[0]}` behind `{k[1]}`  ')
        for x in bad[:: max(1, len(bad) // 20)][:20]: print(f"{x['rva']}: {x['off']} with {x['size']}, below {x['below']} used {x['used']}; PDB {x['mine']} and {x['theirs']}  ")
main()
