#!/usr/bin/env python3
"""engines.py NAME PORT NEW VARIABLES MEMBERS JUDGED... mode=whole|prove statuses=CODE,... [show=N] [out=DIR]: both engines on a program with its PDB, the same functions, for engines.sh. PORT and NEW are `gb c --all --json` with
--engine port and --engine new, VARIABLES `pdb variables`, MEMBERS `pdb members`, JUDGED the parts of `anew ... whole both=2 pdb=`. Only functions that the new engine does are compared: for
the others both ways give the C of the port. Prints one JSON object with all numbers, for engines_table.py; out= gets the texts of the functions where the two differ most."""
import collections, json, os, re, sys
# Behind the others: types.py in this folder is none of Python's.
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import gotos as jumps
WORD = re.compile(r'[A-Za-z_~]\w*')
def functions(p):
    return {int(x['address'], 16): x for x in map(json.loads, open(p, encoding='utf-8', errors='replace')) if 'c' in x}
def bare(c): return re.sub(r'/\*.*?\*/|//[^\n]*', '', c, flags=re.S)
def quiet(c): return re.sub(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])\'', '""', bare(c))
# `(Foo *)x`, `(int)-x`, `(uint)(a + b)`: a type in brackets with an operand right behind it. In `(a) * b` there is a space, and in `f(x)(y)` something in front.
# Functions that never return, as the PDB says or everybody knows. The machine has a call behind such a one that nobody reaches, and the made-up world of the judge comes back from it.
NEVER = re.compile(r'\b(node::Assert|V8_Fatal|node::OnFatalError|_CxxThrowException|_invalid_parameter_noinfo_noreturn|std::_X\w+|std::_Throw\w*|abort|_exit|exit|\w*FatalError|\w*FatalProcess\w*|__fastfail|_invoke_watson|terminate)\(')
CAST = re.compile(r'(?<![\w)\]])\((?:(?:const|struct|enum|union|unsigned|signed) )*[A-Za-z_][\w:]*(?:<[^()]*?>[\w:]*)*(?: ?\*+)?(?: ?\*)*\)(?=[\w(&*~!"-])')
def measure(c):
    q = quiet(c); body = q[q.find('{'):] if '{' in q else q
    lines = [l for l in body.split('\n') if l.strip() and l.strip() not in '{}']
    said = [l for l in lines if not re.fullmatch(r'\s*(?!return|goto|break|continue|else|do\b)[\w:<>,~ *]+?[ *]\w+(?:\[\w+\])*(?:, ?\**\w+(?:\[\w+\])*)*;', l)]
    # `if (x) goto`, `while (x) f()` have a statement behind the bracket and no cast.
    b = re.sub(r'\b(if|while|for|switch|return|sizeof)\b ?', '; ', body)
    return dict(lines=len(lines), statements=len(said), casts=len(CAST.findall(b)), gotos=len(re.findall(r'\bgoto\b', body)), characters=len(re.sub(r'\s+', ' ', body)))
def names(c):
    q = quiet(c); behind = set(re.findall(r'(?:->|\.)\s*([A-Za-z_]\w*)', q)); w = set(WORD.findall(re.sub(r'(?:->|\.)\s*[A-Za-z_]\w*', '', q)))
    return w | {re.sub(r'_\d+$', '', x) for x in w} | {x.rstrip('_') for x in w}, behind
def completed(lines, mode, status):
    """Both modes report what was actually judged. Only whole writes timings after it."""
    if not lines or not lines[-1].endswith('\n') or any(l.startswith(('ATTENTION:', 'blood trap')) for l in lines):
        raise ValueError('interrupted or suspect part')
    ends = [i for i, l in enumerate(lines) if l.startswith('END:')]
    whole = mode == 'whole'
    if ends != [len(lines) - (2 if whole else 1)]:
        raise ValueError('missing or misplaced final count')
    match = re.fullmatch(r'END: given (\d+), judged (\d+), not judged (\d+)\n', lines[ends[0]])
    if not match:
        raise ValueError('invalid final count')
    given, judged, skipped = map(int, match.groups())
    if given != judged + skipped:
        raise ValueError('judged and skipped do not add up')
    if whole:
        if status or not re.fullmatch(r'took \d+ ms to load and group, \d+ to decompile, \d+ to judge\n', lines[-1]):
            raise ValueError('unfinished whole report')
    else:
        totals = [m.groups() for l in lines if (m := re.match(r'functions (\d+), done (\d+), ', l))]
        summary = re.match(r'not right (\d+) of (\d+):', lines[-2]) if len(lines) >= 2 else None
        if mode != 'prove' or len(totals) != 1 or not summary:
            raise ValueError('missing prove summary')
        functions, done = map(int, totals[0])
        findings, total = map(int, summary.groups())
        if functions != given or total != done or not judged <= done <= given or status != int(findings != 0):
            raise ValueError('inconsistent prove summary or exit status')
    return judged

def main():
    a = [x for x in sys.argv[1:] if '=' not in x or os.path.exists(x)]; o = dict(x.split('=', 1) for x in sys.argv[1:] if '=' in x and not os.path.exists(x))
    name, port, new = a[0], functions(a[1]), functions(a[2]); r = collections.Counter(); known = {}; now = None
    for l in open(a[3], encoding='utf-8', errors='replace'):
        if l.startswith('F '): now = known.setdefault(int(l.rsplit('at=', 1)[1], 16), (set(), set()))
        elif l.startswith('V ') and now:
            w = l.rstrip('\n').split(' ', 4); n = w[4].split(' | ')[0]
            if w[2] == '--' and ' | ' in w[4] or w[2] == 'p-': now[w[2] == 'p-' and w[1] == '0'].add(re.sub(r'\W', '_', n))
    members = {re.sub(r'\W', '_', w[2]) for w in (l.rstrip('\n').split('\t') for l in open(a[4], encoding='utf-8', errors='replace')) if len(w) > 3}
    lack = []; r['functions'] = len(set(port) | set(new)); r['port has C'] = len(port); done = [f for f, x in new.items() if x.get('engine', '') == 'new']; r['new engine does'] = len(done); far = []; same = 0
    for f in done:
        if f not in port: r['only the new engine has C'] += 1; continue
        p, q = port[f]['c'], new[f]['c']; same += p == q; r['compared'] += 1; mp, mq = measure(p), measure(q)
        # Jumps into a block apart from the others: they are much harder to read, and how many gotos there are in all says little.
        for who, c, m in ('port', p, mp), ('new', q, mq):
            by = collections.Counter(jumps.gotos(c)); m['jumps into a block'] = sum(by[k] for k in jumps.INTO)
            for k, v in by.items(): r[f'{who} goto: {k}'] += v
        for k in mp: r['port ' + k] += mp[k]; r['new ' + k] += mq[k]
        for k in ('lines', 'casts', 'gotos', 'jumps into a block'): r[f'{k} fewer in new'] += mq[k] < mp[k]; r[f'{k} more in new'] += mq[k] > mp[k]
        (wp, bp), (wq, bq) = names(p), names(q); own, params = known.get(f, (set(), set()))
        for what, all, x, y in (('variables', own, own & wp, own & wq), ('parameters', params, params & wp, params & wq), ('members', None, bp & members, bq & members)):
            r[f'{what} in the PDB'] += len(all) if all is not None else len(x | y); r[f'port {what}'] += len(x); r[f'new {what}'] += len(y); r[f'{what} only port'] += len(x - y); r[f'{what} only new'] += len(y - x)
            r[f'functions that lack {what} of the port'] += bool(x - y)
            if what == 'members' and x - y: lack.append((len(x - y), f, sorted(x - y)[:8]))
        size = port[f].get('size') or new[f].get('size') or 0; n = mp['statements']
        if 15 <= n <= 80: far.append((abs(mq['casts'] - mp['casts']) + 2 * abs(mq['gotos'] - mp['gotos']) + abs(mq['statements'] - mp['statements']) + 2 * len(((own | params) & wp) ^ ((own | params) & wq)) + len((bp ^ bq) & members), f, n))
    wrong = {'new': {}, 'old': {}}; judged = 0; base = min(done) & ~0xffff if done else 0; base = next((b for b in (0x140000000, 0x180000000, 0x100000000) if b <= base < b + 0x40000000), base)
    text = {'new': new, 'old': port}; own = collections.Counter(); never = collections.Counter(); rest = {'new': collections.Counter(), 'old': collections.Counter()}
    statuses = [int(code) for code in o['statuses'].split(',')]
    if not a[5:] or len(statuses) != len(a[5:]):
        sys.exit('missing judge parts or exit codes')
    for p, status in zip(a[5:], statuses):
        with open(p, errors='replace') as source:
            lines = source.readlines()
        try:
            judged += completed(lines, o['mode'], status)
        except ValueError as error:
            sys.exit(f'{name}: {os.path.basename(p)}: {error}')
        for l in lines:
            w = l.split()
            if len(w) > 2 and w[1] in ('wrong', 'counted', 'undecided') and re.fullmatch('[0-9a-f]+', w[0]): w = ['new', *w]          # as `prove` says it
            if len(w) > 3 and w[0] in wrong and re.fullmatch('[0-9a-f]+', w[1]) and w[2] == 'wrong':
                # An import that the C calls by its name: the judge looks for a function far above the place of its pointer (2 to the 40), and the machine calls what the pointer holds.
                m = re.match(r'(?:target|read-again|order) event \d+ at \w+: call (\w+), ', ' '.join(w[3:]))
                if m and base + (1 << 40) <= int(m[1], 16) < base + (1 << 40) + (1 << 30): own[w[0]] += 1; continue
                c = text[w[0]].get(base + int(w[1], 16), {}).get('c', ''); kind = w[3]
                if kind == 'call-lost' and NEVER.search(c): never[w[0]] += 1; continue
                # A constant of an enum as an argument, or stored: another enum has one of the same name with another value.
                if kind in ('argument', 'behind-argument', 'memory') and re.search(r'\bk[A-Z]\w+\b(?!\()', l.split(' IN ', 1)[-1]): kind = 'name-of-an-enum?'
                # The C pushes return addresses and goes on behind the check of the cookie, in whatever stands there.
                if re.search(r'\+ -8\) = 0x1\w{8};', c): kind = 'goes-on-behind-the-cookie'
                wrong[w[0]][w[1]] = kind + ' ' + ' '.join(w[4:])[:240]
            elif len(w) > 3 and w[0] in rest and re.fullmatch('[0-9a-f]+', w[1]) and w[2] in ('counted', 'undecided'): rest[w[0]][w[2] + ' ' + w[3]] += 1
    r['imports by name old'] = own['old']; r['imports by name new'] = own['new']; r['never returns old'] = never['old']; r['never returns new'] = never['new']; r['judged'] = judged; r['same text'] = same
    json.dump(dict(name=name, sums=r, wrong=wrong, rest=rest, lack=[(f'{f:x}', n, m) for n, f, m in sorted(lack, reverse=True)[:30]], far=[(f'{f:x}', d, n) for d, f, n in sorted(far, reverse=True)[:40]]), sys.stdout); print()
    if o.get('out'):
        for d, f, n in sorted(far, reverse=True)[:int(o.get('show', 3))]:
            with open(f"{o['out']}/{name}.{f:x}.c", 'w') as t: t.write(f"// {name} {f:x}: {n} statements, the two differ by {d}\n// ======== the port\n{port[f]['c'].strip()}\n\n// ======== the new engine\n{new[f]['c'].strip()}\n")
if __name__ == '__main__': main()
