#!/usr/bin/env python3
"""arm64.py switches better.blood: the names that programs for ARM64 get, from pkg/ir/better.blood, with commas between them.
arm64.py tell KNOWN LIST FILE...: adds up what `prove` printed for each piece, in Markdown; LIST gets every function whose C is not right: library, address, what, why. Exit status 1 if one is
not in KNOWN, a file of such lines, 3 if a piece did not come to its end."""
import collections, os, re, sys
def tell(known, out, names):
    known = {tuple(l.split()[:2]) for l in open(known) if l[:1] not in '#\n'}; wrong = {}; functions = 0; broke = []; by = collections.defaultdict(collections.Counter)
    for name in names:
        lib = os.path.basename(name).split('.')[0]; s = open(name, errors='replace').read(); m = re.search(r'(?m)^functions (\d+), not', s)
        if not m: broke.append(f'{os.path.basename(name)}: {s.strip().splitlines()[-1][:160] if s.strip() else "nothing"}'); continue
        functions += int(m[1]); by[lib]['all'] += int(m[1])
        for m in re.finditer(r'(?m)^([0-9a-f]+) (?:graph|text) (\S+) at [0-9a-f]+ event \d+: (.*)', s):
            if (lib, m[1]) not in wrong: wrong[lib, m[1]] = (m[2], m[3][:160]); by[lib]['wrong'] += 1; by[lib]['new'] += (lib, m[1]) not in known
    print('| Library | Functions | Different | Not known |\n|---|---|---|---|')
    for lib, c in sorted(by.items()): print(f"| {lib} | {c['all']:,} | {c['wrong']:,} | {c['new']:,} |")
    new = [x for x in wrong if x not in known]; print(f'| all | {functions:,} | {len(wrong):,} | {len(new):,} |')
    for lib, a in sorted(new)[:40]: print(f'\n- {lib} {a}: {" ".join(wrong[lib, a])}')
    gone = [x for x in known if x not in wrong]
    if gone and not broke: print(f'\n{len(gone)} of the known ones are right now: ' + ', '.join(' '.join(x) for x in sorted(gone)[:20]))
    for b in broke[:20]: print(f'\nBroke off: {b}')
    with open(out, 'w') as f: f.writelines(f'{lib} {a} {k} {why}\n' for (lib, a), (k, why) in sorted(wrong.items()))
    return 3 if broke or not functions else 1 if new else 0
def main():
    what, a = sys.argv[1], sys.argv[2:]
    if what == 'switches': print(','.join(re.findall(r'(?m)^    Accepted \{ name: "(\w+)"', open(a[0]).read())))
    else: sys.exit(tell(a[0], a[1], a[2:]))
if __name__ == '__main__': main()
