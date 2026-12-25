#!/usr/bin/env python3
"""engines_table.py KNOWN FILE.json...: the tables of engines.sh, one row for a program, in Markdown. KNOWN has lines `NAME ADDRESS CAUSE` with what is no mistake of the C but the judge's: they
are taken out for both engines alike. Pairs are port / new engine."""
import json, sys
def main():
    known = {tuple(l.split()[:2]) for l in open(sys.argv[1]) if l[:1] not in '#\n'}; all = [json.load(open(f)) for f in sys.argv[2:]]
    all.sort(key=lambda x: x['sums'].get('compared', 0)); total = {}; kinds = {}
    for x in all:
        for e in ('new', 'old'): x['sums']['wrong ' + e] = sum((x['name'], a) not in known for a in x['wrong'][e]); x['sums']['left out ' + e] = len(x['wrong'][e]) - x['sums']['wrong ' + e] + x['sums'].get('imports by name ' + e, 0) + x['sums'].get('never returns ' + e, 0)
        for k, v in x['sums'].items(): total[k] = total.get(k, 0) + v
    rows = [(x['name'], x['sums']) for x in all] + [('**all**', total)]
    def table(head, *cells):
        print('| Program | ' + ' | '.join(head) + ' |\n|' + '---|' * (len(head) + 1))
        for n, s in rows: print(f'| {n} | ' + ' | '.join(c(lambda k: s.get(k, 0)) for c in cells) + ' |')
        print()
    for e, who in (('old', 'the port'), ('new', 'the new engine')):
        by = {}
        for x in all:
            for a, w in x['wrong'][e].items():
                if (x['name'], a) not in known: by[w.split()[0]] = by.get(w.split()[0], 0) + 1
        kinds[who] = by
    rest = {'old': {}, 'new': {}}
    for x in all:
        for e in rest:
            for k, n in x.get('rest', {}).get(e, {}).items(): rest[e][k] = rest[e].get(k, 0) + n
    part = lambda a, b: f'{100 * a / b:.1f}%' if b else '-'; pair = lambda k: lambda g: f"{g('port ' + k):,} / {g('new ' + k):,}"
    print('## What each does, and what is wrong\n'); table(['Functions', 'New engine does', 'Judged', 'Wrong, port', 'Wrong, new', 'Judge\'s own, left out'],
        lambda g: f"{g('functions'):,}", lambda g: f"{g('new engine does'):,} ({part(g('new engine does'), g('functions'))})", lambda g: f"{g('judged'):,}", lambda g: str(g('wrong old')), lambda g: str(g('wrong new')), lambda g: f"{g('left out old')} / {g('left out new')}")
    for who, by in kinds.items(): print(f"Wrong of {who}: " + ', '.join(f'{k} {n}' for k, n in sorted(by.items(), key=lambda y: -y[1])) + ('' if by else 'none') + '.\n')
    # Per kind, those first of which the new engine has more.
    both = [{**{'wrong ' + k: n for k, n in kinds[who].items()}, **rest[e]} for who, e in (('the port', 'old'), ('the new engine', 'new'))]; row = lambda k: (both[0].get(k, 0), both[1].get(k, 0))
    print('## By kind\n\nWhat is `counted` need not be a mistake; `undecided` is what could not be compared.\n\n| Kind | Port | New | |\n|---|---|---|---|')
    for k in sorted({*both[0], *both[1]}, key=lambda k: (row(k)[1] <= row(k)[0], not k.startswith('wrong'), -max(row(k)))): print(f"| {k} | {row(k)[0]} | {row(k)[1]} | {'**more in new**' if row(k)[1] > row(k)[0] else ''} |")
    alone = [(x['name'], a, w) for x in all for a, w in sorted(x['wrong']['new'].items()) if (x['name'], a) not in known and a not in x['wrong']['old']]
    print(f'\nWrong in the new engine and not in the port: {len(alone)}.\n' + ''.join(f"\n- {n} {a} {w[:160].replace('|', '/')}" for n, a, w in alone[:60]) + '\n')
    print('## Names of the PDB in the C\n'); f = lambda w: lambda g: f"{part(g('port ' + w), g(w + ' in the PDB'))} / {part(g('new ' + w), g(w + ' in the PDB'))}"
    o = lambda w: lambda g: f"{g(w + ' only port'):,} / {g(w + ' only new'):,}"
    table(['Variables', 'only in one', 'Parameters', 'only in one', 'Members, of those that either has', 'only in one'], f('variables'), o('variables'), f('parameters'), o('parameters'), f('members'), o('members'))
    print('## The text\n'); more = lambda k: lambda g: f"{g(k + ' fewer in new'):,} / {g(k + ' more in new'):,}"
    table(['Compared', 'Lines', 'fewer / more in new', 'Casts', 'fewer / more in new', 'Jumps into a block', 'fewer / more in new', 'Gotos in all', 'fewer / more in new'], lambda g: f"{g('compared'):,}", pair('lines'), more('lines'), pair('casts'), more('casts'), pair('jumps into a block'), more('jumps into a block'), pair('gotos'), more('gotos'))
    # A goto into a block from outside is what is hard to read; one that leaves a block, or skips code, is not.
    what = sorted({k.split(': ', 1)[1] for k in total if ' goto: ' in k}, key=lambda k: total.get('port goto: ' + k, 0) - total.get('new goto: ' + k, 0))
    if what:
        print('| What the goto does | Port | New | Difference |\n|---|---|---|---|')
        for k in what: a, b = total.get('port goto: ' + k, 0), total.get('new goto: ' + k, 0); print(f'| {k} | {a:,} | {b:,} | {b - a:+,} |')
        print()
if __name__ == '__main__': main()
