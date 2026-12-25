#!/usr/bin/env python3
"""python3 -I gotos.py OLD NEW: what each goto of two engines does, as a table. Both are what `gb c --all --json` prints. Told from the text alone: where the label stands, what is left on the way, how many
go there, and what follows. A function counts if both have it and one of them has a goto; `N functions with more` are those where NEW has more of them."""
import collections, json, re, sys
LABEL = re.compile(r'(?:^|\s)(L\w+|LAB_\w+|code_r\w+|joined_r\w+|switchD_\w+|caseD_\w+)::?(?!:)'); LOOP = ('while', 'for', 'do')
INTO = ('into a loop', 'into a case of a switch', 'into an arm of an if')
def bare(c): return re.sub(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])\'', '""', re.sub(r'/\*.*?\*/|//[^\n]*', '', c, flags=re.S))
def parse(c):
    """For each line: its text, the blocks it stands in as (kind, line that opens it), the outermost first, and what it begins itself."""
    out = []; stack = []
    for i, l in enumerate(c.split('\n')):
        s = t = l.strip()
        if s.startswith('}'):
            if stack: stack.pop()
            t = s[1:].strip()
        m = re.match(r'(else if|else|if|while|for|do|switch)\b', t); out.append((s, tuple(stack), m and m[1]))
        if t.endswith('{'): stack.append((m[1] if m else 'body', i))
    return out
def soon(lines, k, most=5):
    """How many plain statements lead from the label on line `k` to a return, that one too; 0 if there is more, or an `if`."""
    n = 0
    for s, _, kind in lines[k:k + 14]:
        s = re.sub(r'^\s*(?:\w+:\s*)+', '', s)
        if not s: continue
        n += 1
        if kind or s in '{}' or n > most: return 0
        if s.startswith('return'): return n
    return 0
def gotos(c):
    """What each goto of a function does."""
    if 'goto' not in c: return
    c = bare(c); lines = parse(c); at = {}; ways = collections.Counter(re.findall(r'\bgoto (\w+)', c))
    for k, (s, _, _) in enumerate(lines):
        for m in LABEL.finditer(s): at.setdefault(m[1], k)
    for k, (s, own, _) in enumerate(lines):
        for m in re.finditer(r'\bgoto (\w+)', s):
            t = at.get(m[1])
            if t is None: yield 'to no label'; continue
            to = lines[t][1]; same = 0
            while same < min(len(to), len(own)) and to[same] == own[same]: same += 1
            n = soon(lines, t); left = [x[0] for x in own[same:]]; into = [x[0] for x in to[same:]]; loops = sum(x in LOOP for x in left)
            if n: yield 'to a `return` alone' if n == 1 else 'to 2 to 5 statements that end in a return'
            elif into: yield INTO[0] if any(x in LOOP for x in into) else INTO[1] if 'switch' in into else INTO[2]
            elif t < k: yield 'back: a loop made of a goto'
            elif 'switch' in left: yield 'out of a switch, past code behind it'
            elif loops: yield 'out of a loop, past code behind it'
            elif ways[m[1]] == 1: yield 'only one way there: code is skipped'
            else: yield 'several ways to one long end of the function' if len(to) <= 1 else 'several ways to one place in the middle'
def read(f): return {x['address']: x for x in map(json.loads, open(f, encoding='utf-8', errors='replace')) if 'c' in x}
def main():
    a, b = read(sys.argv[1]), read(sys.argv[2]); all = [collections.Counter(), collections.Counter()]; more = [collections.Counter(), collections.Counter()]; n = 0
    for f in a.keys() & b.keys():
        # Only what the new engine has done itself.
        if b[f].get('engine', 'new') != 'new': continue
        x, y = collections.Counter(gotos(a[f]['c'])), collections.Counter(gotos(b[f]['c'])); all[0] += x; all[1] += y
        if y.total() > x.total(): n += 1; more[0] += x; more[1] += y
    print(f'| What the goto does | Old | New | Difference | In the {n:,} functions with more |\n|---|---|---|---|---|')
    for k in sorted(all[0] | all[1], key=lambda k: all[0][k] - all[1][k]): print(f'| {k} | {all[0][k]:,} | {all[1][k]:,} | {all[1][k] - all[0][k]:+,} | {more[1][k] - more[0][k]:+,} |')
    print(f'| **all** | {all[0].total():,} | {all[1].total():,} | {all[1].total() - all[0].total():+,} | {more[1].total() - more[0].total():+,} |')
if __name__ == '__main__': main()
