#!/usr/bin/env python3
"""cases.py: every line of docs/IDENTITIES.md, and divisions as compilers write them, as cases for the makers of pkg/anew. `anew ... forms < CASES` builds both
sides with them, works out what came out for a few inputs, and says whether both sides became one value. See forms.sh.

A line is a number, both sides as programs for a stack machine (tell.blood), and inputs with the result. What a line says about the bits of a value is told to
the engine as a mask over a parameter."""
import ast, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../rules'))
import identities as I
B = I.B
OPS = {'Add': 10, 'Sub': 11, 'Mult': 12, 'BitAnd': 13, 'BitOr': 14, 'BitXor': 15, 'LShift': 16, 'RShift': 17, 'sar': 18, 'USub': 19, 'Invert': 20, 'FloorDiv': 21, 'sdiv': 22, 'Mod': 23, 'srem': 24,
       'Eq': 30, 'NotEq': 31, 'Lt': 32, 'LtE': 33, 'slt': 34, 'sle': 35, 'Gt': 32, 'GtE': 33}
PARAM, CONST, ZEXT, SEXT, TRUNC, JOIN, LNOT, PICK, EITHER, BOTH, PIECE, OVER, UMULH, MULH = 3, 2, 25, 26, 27, 28, 40, 41, 42, 43, 90, 91, 92, 93
def mulh(a, b): return B(I.signed(a) * I.signed(b) >> a.n, a.n)
def umulh(a, b): return B(a.v * b.v >> a.n, a.n)
I.ENV.update(mulh=mulh, umulh=umulh)
class Skip(Exception): pass
def name_of(t):
    if isinstance(t, (ast.BinOp, ast.UnaryOp)): return type(t.op).__name__
    if isinstance(t, ast.Compare): return type(t.ops[0]).__name__
    return t.func.id if isinstance(t, ast.Call) else ''
class Maker:
    """A text as a program. `env` has a case; `params` are the letters whose value the engine is not told."""
    def __init__(s, env, params): s.env, s.params, s.out = env, params, []
    def value(s, t): return eval(compile(ast.Expression(t), '-', 'eval'), s.env)
    def word(s, op, bits, *more):
        if bits == 1: bits = 8
        if bits not in (8, 16, 32, 64): raise Skip
        s.out += [op | bits // 8 << 8, *more]
    def make(s, t, width=None):
        letters = {x.id for x in ast.walk(t) if isinstance(x, ast.Name)} & set(s.params)
        if not letters:
            v = s.value(t); v = B(v, width or 64) if isinstance(v, int) else v; s.word(CONST, v.n, v.v); return v.n
        if isinstance(t, ast.Name):
            k, bits, mask = s.params[t.id]
            if bits == 1: s.word(PARAM, 8, k); s.word(CONST, 8, 1); s.word(13, 8); s.word(CONST, 8, 0); s.word(31, 8); return 1
            s.word(PARAM, bits, k)
            if mask != (1 << bits) - 1: s.word(CONST, bits, mask); s.word(13, bits)
            return bits
        op = name_of(t)
        if op == 'three': return s.make(ast.parse(f'zext({ast.unparse(t.args[0])}, {ast.unparse(t.args[2])}) + zext({ast.unparse(t.args[1])}, {ast.unparse(t.args[2])}) - 1', mode='eval').body)
        if op == 'carry': a, b = map(ast.unparse, t.args); return s.make(ast.parse(f'{a} + {b} < {a}', mode='eval').body)
        n = s.value(t).n
        if op in ('LShift', 'RShift', 'sar'):
            a, b = (t.left, t.right) if isinstance(t, ast.BinOp) else t.args; k = s.value(b)
            if not isinstance(k, int) or k >= n: raise Skip
            s.make(a); s.word(CONST, 8, k); s.word(OPS[op], n); return n
        # A single bit is a truth value to the engine, and no part of anything.
        if op in ('trunc', 'cut') and n == 1: raise Skip
        if op in ('zext', 'sext', 'trunc'):
            m = s.make(t.args[0]); s.word({'zext': ZEXT, 'sext': SEXT, 'trunc': TRUNC}[op], n); return n
        if op == 'cut':
            k = s.value(t.args[1]); m = s.make(t.args[0])
            if k % 8 == 0 and m > 1: s.word(PIECE, n, k // 8)
            else: s.word(CONST, 8, k); s.word(17, m); s.word(TRUNC, n)
            return n
        if op == 'join':
            if s.value(t.args[0]).n != s.value(t.args[1]).n or n > 64: raise Skip
            m = s.make(t.args[0]); s.make(t.args[1]); s.word(JOIN, m); return n
        if op == 'pick': s.make(t.args[0]); s.make(t.args[1], n); s.make(t.args[2], n); s.word(PICK, n); return n
        if op in ('scarry', 'sborrow', 'mulh', 'umulh'):
            m = s.make(t.args[0]); s.make(t.args[1], m)
            if op in ('mulh', 'umulh'):
                if m != 64: raise Skip
                s.word(MULH if op == 'mulh' else UMULH, m)
            else: s.word(OVER, m, 1 if op == 'sborrow' else 0)
            return n
        if op == 'Invert' and n == 1: s.make(t.operand); s.word(LNOT, 8); return 1
        if op in ('USub', 'Invert'): s.make(t.operand); s.word(OPS[op], n); return n
        if op not in OPS: raise Skip
        a, b = (t.left, t.right) if isinstance(t, ast.BinOp) else (t.left, t.comparators[0]) if isinstance(t, ast.Compare) else t.args
        if op in ('Gt', 'GtE'): a, b = b, a
        x, y = s.value(a), s.value(b); w = x.n if isinstance(x, B) else y.n
        s.make(a, w); s.make(b, w)
        if w == 1 and op in ('BitAnd', 'BitOr', 'BitXor', 'NotEq', 'Eq'): s.word({'BitAnd': BOTH, 'BitOr': EITHER, 'BitXor': 31, 'NotEq': 31, 'Eq': 30}[op], 8); return 1
        s.word(OPS[op], w); return n

def cases(a, b, when, r, count, tries=4000):
    """Up to `count` cases of a line, as (left, right, bits of the parameters, inputs with results)."""
    text = ' '.join((a, b, when)); letters, env, ok, left, right = I.compiled(a, b, when); done = 0
    trees = [ast.parse(x, mode='eval').body for x in (a, b)]; big = 'N' in text or 'P' in letters; huge = 'M' in text
    loose = [x for x in letters if x in 'VWXACD']
    for _ in range(tries):
        if done >= count: return
        n = r.choice((8, 16) if huge else (8, 16, 32) if big else (8, 16, 32, 64)); I.widths(env, n)
        case = {x: r.choice([8, 16, 32]) if x == 'm' else I.draw(x, n, r) for x in letters}
        if case.get('m', 1) >= n: continue
        try:
            if not ok(*case.values()): continue
        except (AssertionError, ZeroDivisionError): continue
        # What a condition asks of a value has to be so for all that the engine is told about it.
        masks = {x: (1 << case[x].n) - 1 for x in loose}
        if any(x in when for x in loose if x in 'VWX') and '!= 0' not in when:
            full = {**case, **{x: B(-1, case[x].n) for x in loose}}
            try: free = bool(ok(*full.values()))
            except (AssertionError, ZeroDivisionError): free = False
            if not free: masks = {x: case[x].v for x in loose}
            if not free and any(case[x].v == 0 for x in loose if x in 'VWX'): continue
        params = {x: (k, case[x].n, masks[x]) for k, x in enumerate(loose)}
        try:
            programs = []
            for t in trees: m = Maker({**env, **case}, params); m.make(t, left(*case.values()).n); programs.append(m.out)
            tests = []
            for _ in range(7):
                one = {**case, **{x: B(I.draw(x, n, r).v & masks[x], case[x].n) for x in loose}}
                try:
                    if when and not ok(*one.values()): continue
                    tests.append(([one[x].v for x in loose], left(*one.values()).v))
                except (AssertionError, ZeroDivisionError): continue
        except (Skip, AssertionError, ZeroDivisionError): continue
        if not tests: continue
        done += 1; yield programs[0], programs[1], tests
def magic(d, n, sign, bits=None):
    """The factor and the shift that a compiler takes for a division by `d` of numbers with `bits` bits."""
    if sign:
        for s in range(n, 2 * n):
            c = (1 << s) // d + 1
            if c * d - (1 << s) <= 1 << s - n + 1: return c, s
    for s in range(n, 2 * n + 1):
        c = -(-(1 << s) // d)
        if c * d - (1 << s) <= 1 << s - (bits or n): return c, s
def divisions(r):
    """Divisions and remainders by a number in the ways that compilers write them."""
    for d in sorted({*range(3, 130), *(r.randrange(130, 1 << 12) for _ in range(60)), *(r.randrange(1 << 12, 1 << 31) for _ in range(40)), 1000, 10000, 1000000, 86400, 3600, 24000000, 1000000000}):
        if d & d - 1 == 0: continue
        for n in (32, 64):
            c, s = magic(d, n, True); k = s - n; short = c >> n - 1; f = B(c, n).v; g = c - (1 << n) if short else c
            for base in ('V', '(W + 1900)'):
                if n == 64: high = f'mulh({base}, B({f}, 64))' + (f' + {base}' if short else '')
                else: high = f'cut(sext({base}, 64) * B({g}, 64), 32, 32)' + (f' + {base}' if short else '')
                q = f'sar({high}, {k})'
                yield f'{q} + ({q} >> {n - 1})', f'sdiv({base}, B({d}, {n}))', n
                yield f'{q} + (({high}) >> {n - 1})', f'sdiv({base}, B({d}, {n}))', n
                yield f'{q} - sar({base}, {n - 1})', f'sdiv({base}, B({d}, {n}))', n
                yield f'{base} - ({q} + ({q} >> {n - 1})) * B({d}, {n})', f'srem({base}, B({d}, {n}))', n
                if n == 32: yield f'trunc(sar(sext({base}, 64) * B({c}, 64), {s}), 32) + trunc(sext({base}, 64) * B({c}, 64) >> 63, 32)', f'sdiv({base}, B({d}, 32))', n
            c, s = magic(d, n, False); k = s - n; f = B(c, n).v
            high = f'umulh(V, B({f}, 64))' if n == 64 else f'cut(zext(V, 64) * B({f}, 64), 32, 32)'
            if c >> n: q = f'({high} + ((V - {high}) >> 1)) >> {k - 1}'
            else: q = f'{high} >> {k}'
            if k > (c >> n):
                yield q, f'V // B({d}, {n})', n
                yield f'V - ({q}) * B({d}, {n})', f'V % B({d}, {n})', n
            # Of 1 or 2 bytes, extended to 4 and to 8: that is one extension to the engine.
            if n == 32 and k > 0 and c >> n == 0 and d < 250:
                for m in (8, 16):
                    v = f'zext(trunc(V, {m}), 32)'; q = f'cut(zext({v}, 64) * B({f}, 64), 32, 32) >> {k}'
                    yield q, f'{v} // B({d}, 32)', n
                    yield f'{v} - ({q}) * B({d}, 32)', f'{v} % B({d}, 32)', n
            # An even divisor: a shift before the product.
            c, s = magic(d, n, False, n - 3); k = s - n; f = B(c, n).v
            if k > 0 and c >> n == 0 and 8 * d < 1 << n:
                high = f'umulh(V >> 3, B({f}, 64))' if n == 64 else f'cut(zext(V >> 3, 64) * B({f}, 64), 32, 32)'
                yield f'{high} >> {k}', f'V // B({8 * d}, {n})', n
def write(out, k, left, right, tests):
    f = lambda l: ','.join(f'{x:x}' for x in l)
    out.write(f'{k};{f(left)};{f(right)};' + ';'.join(f(i) + '=' + f'{o:x}' for i, o in tests) + '\n')
def main():
    r = random.Random(int(os.environ.get('SEED', '1'))); out = open(sys.argv[1], 'w'); names = open(sys.argv[2], 'w')
    for k, (_, rule, a, b, when, anew, _, wrong) in enumerate(I.LIST):
        if wrong: continue
        names.write(f'{k};{anew};{rule or "-"}: {a} -> {b}' + (f' if {when}' if when else '') + '\n')
        for left, right, tests in cases(a, b, when, r, int(os.environ.get('COUNT', '40'))): write(out, k, left, right, tests)
    names.write('1000;yes;divisions by a number with a sign, and without\n1001;yes;remainders\n')
    for a, b, n in divisions(r):
        env = dict(I.ENV); env['B'] = B; I.widths(env, n); v = B(5, n); env.update(V=v, W=v); x = 'W' if 'W' in a else 'V'
        env[x] = v; programs = []
        for t in (a, b): m = Maker(env, {x: (0, n, (1 << n) - 1)}); m.make(ast.parse(t, mode='eval').body); programs.append(m.out)
        code = compile(b, '-', 'eval'); tests = []; d = int(b[b.rindex('B(') + 2:].split(',')[0])
        for _ in range(12):
            y = I.draw('V', n, r).v if r.randrange(2) else (r.getrandbits(n) // d * d + r.randrange(-1, 2)) % (1 << n)
            env[x] = B(y, n); tests.append(([y], eval(code, env).v))
        write(out, 1001 if '%' in b or 'srem' in b else 1000, programs[0], programs[1], tests)
if __name__ == '__main__': main()
