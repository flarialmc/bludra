#!/usr/bin/env python3
"""judged.py PROGRAM PARTS LIST FILE...: adds up what the PARTS parts of judge.sh printed: a table for people on standard output, in Markdown, and into LIST each function
whose C is not simply right: address, standing, kind, why. Those of known.txt are told apart. Fails if a part is missing, did not come to its end, or lost functions on its way."""
import collections, os, re, sys
def main():
    program, parts, out, names = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4:]
    known = {int(l.split()[1], 16): l.split()[2] for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'known.txt')) if l.split()[:1] == [program]}
    total = collections.Counter(); why = {}; found = []; whole = 0
    for name in names:
        lines = open(name, encoding='utf-8', errors='replace').read().splitlines()
        if not lines or not lines[-1].startswith('took '): print(f'{name}: broke off: {lines[-1][:200] if lines else "nothing"}'); continue
        # What it was given, what it judged and what it could not. An older judge does not say it.
        end = [re.fullmatch(r'END: given (\d+), judged (\d+), not judged (\d+)', l) for l in lines if l.startswith('END: ')]
        if any(not m or int(m[1]) != int(m[2]) + int(m[3]) for m in end): print(f'{name}: functions given to the judge are missing: {[l for l in lines if l.startswith("END: ")]}'); continue
        for m in end: total['end.given'] += int(m[1]); total['end.not'] += int(m[3])
        whole += 1
        for l in lines:
            w = l.split(' ')
            if w[0] == 'sum' and len(w) == 3: total[w[1]] += int(w[2])
            elif w[0] == 'why' and len(w) > 3: why.setdefault(int(w[1]), ' '.join(w[3:]))
            elif w[0] == 'new' and len(w) > 3: found.append((int(w[1], 16), w[2], w[3], ' '.join(w[4:])))
    n = collections.Counter(); kinds = collections.Counter()
    for k, v in total.items():
        m = re.fullmatch(r'(small|middle|big)\.(\d+)\.(n|kinds)', k)
        if m: (n if m[3] == 'n' else kinds)[int(m[2])] += v
    functions = sum(n.values()); share = lambda a, b: f'{100 * a / b:.2f}%' if b else '-'
    stands = collections.Counter(s for _, s, _, _ in found); judged = total['prove.judged']
    print(f'| | |\n|---|---|\n| Functions | {functions:,} |\n| Done by the engine | {n[0]:,} ({share(n[0], functions)}) |\n| Judged, one of each kind | {judged:,} |')
    if total['end.not']: print(f'| Given to the judge, and not judged | {total["end.not"]:,} of {total["end.given"]:,} |')
    for s in ('wrong', 'undecided', 'counted'): print(f'| {s.capitalize()} | {stands[s]:,} ({share(stands[s], judged)}) |')
    new = [(a, k, y) for a, s, k, y in found if s == 'wrong' and a not in known]
    print(f'| Wrong and not known | {len(new):,} |')
    by = collections.Counter((s, k) for _, s, k, _ in found)
    if by: print('\n| Standing | Kind | Functions |\n|---|---|---|'); [print(f'| {s} | {k} | {c:,} |') for (s, k), c in sorted(by.items(), key=lambda x: (x[0][0] != 'wrong', x[0][0] != 'undecided', -x[1]))]
    if any(k for k in n if k): print('\n| Why a function is not done | Functions |\n|---|---|'); [print(f'| {why.get(k, k)} | {c:,} |') for k, c in n.most_common() if k]
    with open(out, 'w') as f: f.writelines(f'{a:x} {s}{" (known: " + known[a] + ")" if a in known else ""} {k} {y}'.rstrip() + '\n' for a, s, k, y in sorted(found))
    if whole != parts or not judged: sys.exit(f'judged.py: {whole} of {parts} parts, {judged} functions judged')
if __name__ == '__main__': main()
