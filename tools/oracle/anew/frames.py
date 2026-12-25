"""frames.py FILE...: adds up what `anew frames` says of programs with their PDB, frames.blood: does what is only written in the frame belong to what lies below it, whose address a call gets?
A file for each program. right: one variable of the PDB holds both, wholly. wrong: it holds only one of them, or the first ends before the other. not said: the PDB has no variable there."""
import os, sys
from collections import Counter, defaultdict

def read(path, what='silent '):
    for line in open(path, encoding='utf-8', errors='replace'):
        if not line.startswith(what): continue
        c = [x.strip() for x in line.rstrip('\n').split(' | ')]
        if len(c) not in (10, 11, 12): continue
        off, size, ty, zero, puts = c[1].split()
        below, room, used, kind, many = c[2].split()
        between, silent = map(int, c[3].split())
        before, after, call, target, place = c[4].split()
        spot = lambda t: t if t in '?-' else (int(t.split()[0]), int(t.split()[1]), (t + ' ').split(' ', 2)[2].strip())
        yield dict(rva=c[0].split()[1], off=int(off), size=int(size), ty=int(ty), zero=zero == 'true', puts=int(puts), below=int(below), room=int(room), used=int(used), kind=int(kind), many=many == 'true',
                   between=between, silent=silent, before=int(before), after=int(after), target=target, mine=spot(c[5]), theirs=spot(c[6]), spots=int(c[7]), asks=int(c[8]), handlers=int(c[9]), shown=tuple(map(int, (c + ["0 0 0"])[10].split())), lives=tuple(map(int, (c + ["", "1 1"])[11 if len(c) == 12 else -1].split())))

def said(x):
    """What the PDB has at the place and at the object below. A variable that is not there when the call happens, or of which nobody can say it, says nothing."""
    return x['mine'] if x['lives'][0] == 1 or x['mine'] == '?' else '-', x['theirs'] if x['lives'][1] == 1 or x['theirs'] == '?' else '-'
def verdict(x):
    a, b = said(x)
    if a == '?' : return 'not said'
    if a != '-': return 'wrong' if a[0] > x['below'] else 'right' if x['off'] + x['size'] <= a[0] + a[1] else 'wrong'
    if b != '-': return 'wrong'
    return 'not said'
def cause(x):
    a, b = said(x)
    if a != '-': return 'a variable of its own' if a[0] == x['off'] else 'in another variable' if a[0] > x['below'] else 'reaches beyond it'
    return 'nameless, behind the end'

def typed(path):
    """What a reader sees: variables of the frame that have a structure of the book as their type."""
    spot = lambda t: '-' if t == '-' else (int(t.split(' ')[0]), int(t.split(' ')[1]), (t + ' ').split(' ', 2)[2].strip())
    for line in open(path, encoding='utf-8', errors='replace'):
        if not line.startswith('typed '): continue
        c = [x.strip() for x in line.rstrip('\n').split(' | ')]
        off, size, known, reach, own, call, name = (c[1] + ' ').split(' ', 6)
        lives, var = c[2].split(' ', 1)
        uses = []
        for t in c[3:]:
            o, n, how, asks, alive, at = t.split(' ', 5)
            uses.append(dict(off=int(o), size=int(n), how=int(how), asks=int(asks), var=spot(at) if alive == '1' else '-'))
        yield dict(rva=c[0].split()[1], off=int(off), size=int(size), known=int(known), own=own == '1', call=call, name=name.strip(), var=spot(var) if lives == '1' else '-', uses=uses)
def mistake(x, u):
    """'' if the PDB has both in one variable, None if it says nothing, or what is wrong."""
    a, b = x['var'], u['var']
    if b != '-':
        if b[0] > x['off']: return 'swallows a variable of its own'
        return '' if u['off'] + u['size'] <= b[0] + b[1] else 'reaches beyond the variable'
    if a != '-' and u['off'] >= a[0] + a[1]: return 'nameless, behind the end'
def judge(x):
    said = [m for m in (mistake(x, u) for u in x['uses'] if u['off'] != x['off']) if m is not None]
    for m in ('swallows a variable of its own', 'reaches beyond the variable', 'nameless, behind the end'):
        if m in said: return m
    return 'right' if said else 'not said'
def report(path):
    rows = list(typed(path))
    if not rows: return
    kinds = ('right', 'swallows a variable of its own', 'reaches beyond the variable', 'nameless, behind the end', 'not said')
    def show(name, key):
        t = defaultdict(Counter)
        for x in rows: t[key(x)][judge(x)] += 1
        print(f'\n| {name} | objects | ' + ' | '.join(kinds) + ' | wrong of those said |\n|---' + '|---:' * (len(kinds) + 2) + '|')
        for k, c in sorted(t.items(), key=lambda y: str(y[0])):
            n = sum(c.values()); said = n - c['not said']
            print(f'| {k} | {n:,} | ' + ' | '.join(f'{c[q]:,}' for q in kinds) + (f" | {100 * (said - c['right']) / said:.1f}% |" if said else ' | - |'))
    print('\n### What a reader sees: variables of the frame with a structure of the book')
    show('all', lambda x: 'all')
    show('size', lambda x: 'known' if x['known'] else 'guessed, with what the function itself writes' if x['own'] else 'guessed, as the called function shows it')
    behind = lambda x: any(u['asks'] & 3 for u in x['uses'] if u['off'] > x['off'])
    start = lambda x: any(u['asks'] & 1 for u in x['uses'] if u['off'] == x['off'])
    show('handlers', lambda x: ('one asks for a place behind the start, and reads the start too' if start(x) else 'one asks for a place behind the start, and none reads the start') if behind(x) else 'none asks behind the start')
    show('the wrong place is', lambda x: next(('only written' if u['how'] == 2 else 'read' for u in x['uses'] if u['off'] != x['off'] and mistake(x, u)), 'there is none'))
    bad = [x for x in rows if judge(x) not in ('right', 'not said')]
    print('\nWrong in', len({x['rva'] for x in bad}), 'functions  ')
    for x in bad[:: max(1, len(bad) // 25)][:25]:
        u = next(u for u in x['uses'] if u['off'] != x['off'] and mistake(x, u)); print(f"{x['rva']}: {x['off']} with {x['size']}, `{x['name']}`: {judge(x)}: {u['off']} with {u['size']}; PDB {x['var']} and {u['var']}  ")

def held(path):
    rows = list(read(path, 'held '))
    if not rows: return
    print('\n### Read again behind a call that gets the address of something below it, with no write between')
    table('what is written', rows, lambda x: 'always the same number' if x['zero'] else 'something else')
    same = [x for x in rows if x['zero']]
    table('the same number: what lies between', same, lambda x: 'nothing' if x['between'] == 0 else 'others')
    table('the same number: distance', same, lambda x: steps(x['off'] - x['below'], (8, 16, 32, 64, 128, 256)))
    for x in [x for x in same if verdict(x) == 'wrong'][:15]: print(f"{x['rva']}: {x['off']} with {x['size']}, below {x['below']}; PDB {x['mine']} and {x['theirs']}  ")
def ends(x):
    at, size, reach = x['shown'][:3]
    if not size and not reach: return 'nothing is shown'
    if size: return 'its size is known, and the place lies behind it' if x['off'] >= at + size else 'its size is known, and the place lies in it' if x['off'] >= at else 'the address is behind the place'
    if x['off'] >= at + reach: return 'only members, and the place lies behind them'
    return 'only members, and the place lies between them' + (', made of what the function itself writes too' if x['shown'][3:] == (1,) else '')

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
        report(f)
        held(f)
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
        word = lambda x: 'reads it' if x['asks'] & 1 else 'gives an address between' if x['asks'] & 2 else 'one of them is not understood' if x['asks'] & 4 else 'there are some, and they say nothing' if x['handlers'] else 'there are none'
        table('nothing else between: handlers that destroy', near, word)
        table('is the variable there when the call happens: at the place, below; 2: nobody can say', near, lambda x: x['lives'])
        book = [x for x in rows if x['after'] and x['shown'][2] and x['shown'][0] <= x['off'] < x['shown'][0] + (x['shown'][1] or x['shown'][2])]
        table('all that lie in what the called function shows, whatever is between', book, lambda x: ends(x) + (', nothing between' if x['between'] == x['silent'] else ', something between') + (', a handler asks' if x['asks'] & 3 else ''))
        rule = [x for x in near if not x['before'] and not x['asks'] & 3]
        table('and the address not given before, and no handler asks: what lies below', rule, shape)
        rule = [x for x in rule if x['used']]
        table('and the function uses it itself: what the called function shows', rule, ends)
        rule = [x for x in rule if not x['shown'][1] or x['off'] < sum(x['shown'][:2])]
        table('and the function uses what lies below itself: THE RULE', rule, lambda x: 'all')
        objects = defaultdict(list)
        for x in rule: objects[x['rva'], x['below']].append(verdict(x))
        c = Counter('wrong' if 'wrong' in v else 'right' if 'right' in v else 'not said' for v in objects.values())
        print(f"\nThe rule by objects, wrong if one place is: {len(objects):,}, right {c['right']:,}, wrong {c['wrong']:,}, not said {c['not said']:,}")
        bad = [x for x in rule if verdict(x) == 'wrong']
        print('\nThe wrong ones of the rule: ' + ', '.join(f'{n:,} {k}' for k, n in Counter(map(cause, bad)).most_common()) + '  ')
        for k, n in Counter((x['mine'] if x['mine'] == '-' else x['mine'][2], x['theirs'] if x['theirs'] in ('-', '?') else x['theirs'][2]) for x in bad).most_common(25): print(f'{n} `{k[0]}` behind `{k[1]}`  ')
        for x in bad[:: max(1, len(bad) // 20)][:20]: print(f"{x['rva']}: {x['off']} with {x['size']}, below {x['below']} used {x['used']}; PDB {x['mine']} and {x['theirs']}  ")
main()
