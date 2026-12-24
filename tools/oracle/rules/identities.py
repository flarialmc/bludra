#!/usr/bin/env python3
"""identities.py [--write|--control] [NAME...]: what the rules know about expressions, as identities with their conditions, and a check of every one.

Each line of LIST is `from`, `to` and `if`. The three are the text of docs/IDENTITIES.md and at the same time the program that is checked: for all
values of 3 and 4 bits (with four or more letters of 2 and 3), and at random for 8, 16, 32 and 64. A line marked WRONG is what Ghidra does although it is not
true; for those the check has to find a case that shows it. --write writes the page. --control leaves
out each condition, and gives each line the result of the next one: both have to be noticed."""
import inspect, itertools, os, random, re, sys

class B:
    """A number of `n` bits."""
    __slots__ = ('v', 'n')
    def __init__(s, v, n): s.v = v & ((1 << n) - 1); s.n = n
    def of(s, o):
        if isinstance(o, int): return o & ((1 << s.n) - 1)
        assert o.n == s.n, f'{s.n} and {o.n} bits'
        return o.v
    def __add__(s, o): return B(s.v + s.of(o), s.n)
    def __radd__(s, o): return s + o
    def __sub__(s, o): return B(s.v - s.of(o), s.n)
    def __rsub__(s, o): return B(o - s.v, s.n)
    def __mul__(s, o): return B(s.v * s.of(o), s.n)
    def __and__(s, o): return B(s.v & s.of(o), s.n)
    def __or__(s, o): return B(s.v | s.of(o), s.n)
    def __xor__(s, o): return B(s.v ^ s.of(o), s.n)
    def __floordiv__(s, o): return B(s.v // s.of(o), s.n)
    def __mod__(s, o): return B(s.v % s.of(o), s.n)
    def __invert__(s): return B(~s.v, s.n)
    def __neg__(s): return B(-s.v, s.n)
    # A shift by the width or more gives 0, as in p-code. The processor cuts the count before.
    def __lshift__(s, i): assert i >= 0; return B(s.v << i if i < s.n else 0, s.n)
    def __rshift__(s, i): assert i >= 0; return B(s.v >> i, s.n)
    def __eq__(s, o): return B(s.v == s.of(o), 1)
    def __ne__(s, o): return B(s.v != s.of(o), 1)
    def __lt__(s, o): return B(s.v < s.of(o), 1)
    def __le__(s, o): return B(s.v <= s.of(o), 1)
    def __gt__(s, o): return B(s.v > s.of(o), 1)
    def __ge__(s, o): return B(s.v >= s.of(o), 1)
    def __bool__(s): return s.v != 0
    def __hash__(s): return hash((s.v, s.n))
    def __repr__(s): return f'{s.v:#x}:{s.n}'
def signed(x): return x if isinstance(x, int) else x.v - (1 << x.n) if x.v >> (x.n - 1) else x.v
def slt(a, b): return B(signed(a) < signed(b), 1)
def sle(a, b): return B(signed(a) <= signed(b), 1)
def sar(x, i): assert i >= 0; return B(signed(x) >> i, x.n)
def zext(x, n): assert n >= x.n; return B(x.v, n)
def sext(x, n): assert n >= x.n; return B(signed(x), n)
def cut(x, k, m): assert k >= 0 and m > 0 and k + m <= x.n; return B(x.v >> k, m)
def trunc(x, m): return cut(x, 0, m)
def join(a, b): return B(a.v << b.n | b.v, a.n + b.n)
def quotient(a, b): q = abs(a) // abs(b); return -q if (a < 0) != (b < 0) else q
def sdiv(a, b): return B(quotient(signed(a), signed(b)), a.n)
def srem(a, b): x, y = signed(a), signed(b); return B(x - quotient(x, y) * y, a.n)
def pop(x): return B(bin(x.v).count('1'), x.n)
def lz(x): return B(x.n - x.v.bit_length(), x.n)
def carry(a, b): return B(a.v + b.v >> a.n, 1)
def scarry(a, b): return B(not -(1 << a.n - 1) <= signed(a) + signed(b) < 1 << a.n - 1, 1)
def sborrow(a, b): return B(not -(1 << a.n - 1) <= signed(a) - signed(b) < 1 << a.n - 1, 1)
def pick(a, x, y): return x if a else y
def three(less, equal, n): return zext(less, n) + zext(equal, n) - 1

LIST, group = [], ''
def section(name): global group; group = name
def same(rule, a, b, when='', anew='no', note='', wrong=False): LIST.append((group, rule, a, b, when, anew, note, wrong))
def wrong(rule, a, b, when='', note=''): same(rule, a, b, when, '', note, True)

section('Sums and products')
same('termorder', 'c + V', 'V + c', '', 'yes', 'the same for `*`, `&`, `|`, `^`, `==`, `!=`')
same('identityel', 'V + 0', 'V', '', 'yes')
same('identityel', 'V * 1', 'V', '', 'yes')
same('identityel', 'V * 0', 'zero(n)', '', 'yes')
same('addmultcollapse', '(V + c) + d', 'V + (c + d)', '', 'yes')
same('addmultcollapse', '(V * c) * d', 'V * (c * d)', '', 'yes')
same('collect_terms', 'V * c + V * d', 'V * (c + d)', '', 'yes', 'over a whole sum, not only two neighbours: `anew` sees neighbours')
same('collect_terms', 'V * c + V', 'V * (c + 1)', '', 'yes')
same('collect_terms', 'V * c - V', 'V * (c - 1)', '', 'no', '`shl`, `sub`: times 7')
same('collect_terms', 'V - V * c', 'V * (1 - c)')
same('collect_terms', '(V + W * c) + V * d', 'V * (d + 1) + W * c')
same('sub2add', 'V - W', 'V + W * -1', '', 'other', '`anew` keeps `V - W`')
same('2comp2mult', '-V', 'V * -1', '', 'other', '`anew` keeps `-V`')
same('2comp2sub', 'V + -W', 'V - W', '', 'yes')
same('collect_terms', '(V - W) + W', 'V')
same('collect_terms', '(V + W) - W', 'V')
same('collect_terms', '(V + W) - V', 'W')
same('shift2mult', 'V << i', 'V * pow2(i)', 'i < n', 'yes', '`anew` up to 6; Ghidra next to other arithmetic')
same('distribute_int_mult_add', '(V + c) * d', 'V * d + c * d', '', 'no', 'Ghidra only where it lets terms meet')
same('signshift', 'V >> n - 1', 'sar(V, n - 1) * -1', '', 'no', 'Ghidra only if it goes into arithmetic or a comparison')

section('Masks')
same('trivialarith', 'V & V', 'V', '', 'yes')
same('trivialarith', 'V | V', 'V', '', 'yes')
same('trivialarith', 'V ^ V', 'zero(n)', '', 'yes')
same('identityel', 'V | 0', 'V', '', 'yes')
same('identityel', 'V ^ 0', 'V', '', 'yes')
same('ormask', 'V | ones(n)', 'ones(n)', '', 'yes')
same('andmask', 'V & c', 'V', 'V & ~c == 0', 'part', '`anew` works out the bits when a mask is made: `Engine.may`')
same('andmask', 'V & W', 'zero(n)', 'V & W == 0', 'no', 'no bit can be set in both')
same('orcollapse', 'V | c', 'c', 'V & ~c == 0')
same('andorlump', '(V & c) & d', 'V & (c & d)', '', 'yes')
same('andorlump', '(V | c) | d', 'V | (c | d)')
same('andorlump', '(V ^ c) ^ d', 'V ^ (c ^ d)')
same('xorswap', 'V ^ (V ^ W)', 'W', '', 'yes')
same('negatenegate', '~~V', 'V', '', 'yes')
same('negateidentity', 'V & ~V', 'zero(n)')
same('negateidentity', 'V | ~V', 'ones(n)')
same('negateidentity', 'V ^ ~V', 'ones(n)')
same('humptyor', '(V & W) | (V & X)', 'V & (W | X)')
same('humptyor', '(V & c) | (V & d)', 'V', 'c | d == -1')
same('anddistribute', '(V | W) & c', 'V & c', 'W & c == 0')
same('anddistribute', '(V | W) & c', '(V & c) | W', 'W & ~c == 0', 'no', 'Ghidra does this only if a term goes away; otherwise leave it')
same('andcommute', '(V << i) & c', '(V & c >> i) << i')
same('andcommute', '(V >> i) & c', '(V & c << i) >> i')
same('highorderand', '(V + c) & -pow2(i)', 'V + (c & -pow2(i))', 'V & low(i) == 0', 'no', 'alignment of the stack')
same('bitundistribute', 'zext(V, N) & zext(W, N)', 'zext(V & W, N)', '', 'no', 'the same for `|` and `^`')
same('bitundistribute', 'sext(V, N) ^ sext(W, N)', 'sext(V ^ W, N)', '', 'no', 'the same for `&` and `|`')
same('bitundistribute', '(V << i) | (W << i)', '(V | W) << i', '', 'no', 'the same for `&`, `^` and both shifts to the right')
same('bitundistribute', 'sar(V, i) & sar(W, i)', 'sar(V & W, i)')
same('subzext', 'V & low(m)', 'zext(trunc(V, m), n)', '', 'yes', 'the other way round in Ghidra')

section('Shifts')
same('trivialshift', 'V << i', 'zero(n)', 'i >= n', 'other', 'the processor cuts the count, so a decoder never makes it')
same('doubleshift', '(V << i) << j', 'V << i + j', 'i + j < n', 'part', '`anew` not if one count is up to 6 and the other above')
same('doubleshift', '(V << i) << j', 'zero(n)', 'i + j >= n')
same('doubleshift', '(V >> i) >> j', 'V >> i + j', 'i + j < n')
same('doubleshift', '(V >> i) >> j', 'zero(n)', 'i + j >= n')
same('doublearithshift', 'sar(sar(V, i), j)', 'sar(V, min(i + j, n - 1))')
same('doubleshift', '(V >> i) << i', 'V & ~low(i)')
same('doubleshift', '(V << i) >> i', 'V & low(n - i)', 'i < n')
same('doubleshift', '(V << i) >> j', '(V & low(n - i)) >> j - i', 'i < j < n')
same('doubleshift', '(V << i) >> j', '(V & low(n - i)) << i - j', 'j < i < n')
same('leftright', 'sar(V << i, i)', 'sext(trunc(V, n - i), n)', 'i < n', 'no', 'if `n - i` bits are 1, 2, 4 or 8 bytes')
same('rightshiftand', '(V & c) >> i', 'V >> i', 'c >> i == ones(n) >> i and i < n')
same('shiftand', '(V & c) << i', 'V << i', '(V & ~c) << i == 0', 'no', 'the mask clears only what is 0 or shifted out')
same('shiftbitops', '(V + W) << i', 'V << i', 'W << i == 0', 'no', 'the same for `|` and `^`')
same('shiftbitops', '(V | W) >> i', 'V >> i', 'W >> i == 0', 'no', 'the same for `^`, not for `+`: it carries')
same('shiftbitops', '(V & W) >> i', 'zero(n)', 'W >> i == 0')
same('zextcommute', 'zext(V, N) >> i', 'zext(V >> i, N)', '', 'part', '`anew` knows the 0')
same('zextshiftzext', 'zext(zext(V, N) << i, M)', 'zext(V, M) << i', 'i <= N - n')
same('concatshift', 'join(V, W) >> i', 'zext(V, N) >> i - n', 'i >= n')
same('concatshift', 'sar(join(V, W), i)', 'sar(sext(V, N), i - n)', 'i >= n')
same('shiftpiece', '(zext(V, N) << n) + zext(W, N)', 'join(V, W)', '', 'no', 'the same with `|`. `shl`, `or` puts two halves together everywhere')
same('shiftpiece', '(zext(V, M) << n) + zext(W, M)', 'zext(join(V, W), M)')
same('shiftpiece', '(sext(V, M) << n) + zext(W, M)', 'sext(join(V, W), M)')
same('shiftpiece', '(zext(sar(V, n - 1), N) << n) + zext(V, N)', 'sext(V, N)')

section('Extensions and parts')
same('zextshiftzext', 'zext(zext(V, N), M)', 'zext(V, M)', '', 'yes')
same('', 'sext(sext(V, N), M)', 'sext(V, M)', '', 'yes')
same('', 'sext(zext(V, N), M)', 'zext(V, M)', '', 'yes')
same('', 'sext(V, N)', 'zext(V, N)', 'sle(0, V)', 'no', 'if the sign cannot be set')
same('andzext', 'sext(V, N) & low(n, N)', 'zext(V, N)', '', 'yes')
same('andzext', 'join(W, V) & low(n, N)', 'zext(V, N)', '', 'yes')
same('subzext', 'zext(cut(V, k, m), n)', '(V >> k) & low(m)', 'k + m <= n', 'other')
same('subzext', 'zext(cut(V, k, m) >> i, n)', '(V >> k + i) & low(m - i)', 'k + m <= n and i < m')
same('doublesub', 'cut(cut(V, k, m), i, j)', 'cut(V, k + i, j)', 'k + m <= n and i + j <= m and j > 0')
same('subextcomm', 'cut(zext(V, N), k, m)', 'cut(V, k, m)', 'k + m <= n', 'part', 'the same for `sext`. `anew` for `k` = 0')
same('subextcomm', 'cut(zext(V, N), k, m)', 'zext(cut(V, k, n - k), m)', 'k < n < k + m')
same('subextcomm', 'cut(sext(V, N), k, m)', 'sext(cut(V, k, n - k), m)', 'k < n < k + m')
same('subcancel', 'cut(zext(V, N), k, m)', 'zero(m)', 'n <= k and k + m <= N', 'yes')
same('signform', 'cut(sext(V, M), k, n)', 'sar(V, n - 1)', 'n <= k and k + n <= M', 'no', '`cdq` and `cqo`')
same('subcancel', 'trunc(V & c, m)', 'trunc(V, m)', 'trunc(c, m) == -1')
same('shiftsub', 'cut(V << i, k, m)', 'cut(V, k - i, m)', 'i <= k and k + m <= n')
same('subnormal', 'cut(V >> i, k, m)', 'cut(V, k + i, m)', 'k + i + m <= n', 'no', 'the same for `sar`')
same('subnormal', 'cut(V >> i, k, m)', 'zext(cut(V, k + i, n - k - i), m)', 'k + i < n < k + i + m and k + m <= n')
same('subnormal', 'cut(sar(V, i), k, m)', 'sext(cut(V, k + i, n - k - i), m)', 'k + i < n < k + i + m and k + m <= n')
same('subcommute', 'trunc(V + W, m)', 'trunc(V, m) + trunc(W, m)', '', 'part', 'the same for `-` and `*`. `anew` if both are shorter already')
same('subcommute', 'trunc(V << i, m)', 'trunc(V, m) << i')
same('subcommute', 'cut(V ^ W, k, m)', 'cut(V, k, m) ^ cut(W, k, m)', 'k + m <= n', 'no', 'the same for `&`, `|` and `~`')
same('subcommute', 'trunc(zext(V, N) // zext(W, N), n)', 'V // W', 'W != 0', 'no', 'the same for `%`: how short divisions come out of a wide one')
same('subcommute', 'trunc(sdiv(sext(V, N), sext(W, N)), n)', 'sdiv(V, W)', 'W != 0 and not (V == smin and W == -1)', 'no', 'the same for `srem`. In the excluded case the processor stops')
same('humptydumpty', 'join(cut(V, k + i, j), cut(V, k, i))', 'cut(V, k, i + j)', 'i > 0 and j > 0 and k + i + j <= n')
same('dumptyhump', 'cut(join(V, W), k, m)', 'cut(W, k, m)', 'k + m <= n', 'part')
same('dumptyhump', 'cut(join(V, W), k, m)', 'cut(V, k - n, m)', 'n <= k and k + m <= N', 'part')
same('piece2zext', 'join(zero(n), V)', 'zext(V, N)', '', 'yes')
same('piece2sext', 'join(sar(V, n - 1), V)', 'sext(V, N)')
same('concatzext', 'join(zext(V, N), W)', 'zext(join(V, W), N + n)')
same('concatzero', 'join(V, zero(n))', 'zext(V, N) << n')
same('concatleftshift', 'join(V, zext(W, N) << n)', 'join(join(V, W), zero(n))')
same('concatcommute', 'join(V & c, W)', 'join(V, W) & join(c, ones(n))')
same('concatcommute', 'join(V | c, W)', 'join(V, W) | join(c, zero(n))', '', 'no', 'the same for `^`, and with the lower half')
same('andpiece', 'join(V, W) & P', 'zext(W, N) & P', 'P >> n == 0')

section('Comparisons')
same('trivialarith', 'V == V', 'yes', '', 'yes', '`<=` too; `!=` and `<` are false')
same('less2zero', 'V < 0', 'no', '', 'yes')
same('less2zero', '0 < V', 'V != 0', '', 'yes')
same('less2zero', 'V < ones(n)', 'V != -1')
same('less2zero', 'ones(n) < V', 'no')
same('lessequal2zero', 'V <= 0', 'V == 0', '', 'yes')
same('lessequal2zero', 'V <= ones(n)', 'yes')
same('lessequal2zero', 'ones(n) <= V', 'V == -1')
same('lessone', 'V < 1', 'V == 0', '', 'yes')
same('intlessequal', 'V <= c', 'V < c + 1', 'c != -1', 'no', 'so that equal tests meet')
same('intlessequal', 'c <= V', 'c - 1 < V', 'c != 0')
same('intlessequal', 'sle(V, c)', 'slt(V, c + 1)', 'c != smax')
same('intlessequal', 'sle(c, V)', 'slt(c - 1, V)', 'c != smin')
same('equal2zero', 'V - W == 0', 'V == W', '', 'yes')
same('equal2constant', 'V + c == d', 'V == d - c', '', 'yes', 'Ghidra only if every reader of the sum compares it')
same('equal2constant', '-V == c', 'V == -c', '', 'part', '`anew` for 0')
same('equal2constant', '~V == c', 'V == ~c')
same('xorcollapse', 'V ^ W == 0', 'V == W', '', 'yes')
same('xorcollapse', 'V ^ c == d', 'V == c ^ d')
same('zexteliminate', 'zext(V, N) == zext(c, N)', 'V == c', '', 'yes', 'the same for `<` and `<=`')
same('zextsless', 'slt(zext(V, N), zext(c, N))', 'V < c', '', 'no', 'the same for `sle`; and with two extended values')
same('slesstoless', 'slt(V, W)', 'V < W', 'sle(0, V) and sle(0, W)')
same('testsign', 'sar(V, n - 1) != 0', 'slt(V, 0)', '', 'no', 'the same with `>>`')
same('testsign', 'sar(V, n - 1) == ones(n)', 'slt(V, 0)')
same('testsign', 'sar(V, n - 1) == 0', 'sle(zero(n), V)')
same('sless2zero', 'slt(V & c, 0)', 'slt(V, 0)', 'slt(c, 0)')
same('sless2zero', 'slt(~V, 0)', 'slt(ones(n), V)')
same('sless2zero', 'slt(cut(V, k, m), 0)', 'slt(V, 0)', 'k + m == n')
same('sless2zero', 'slt(join(V, W), 0)', 'slt(V, 0)')
same('sless2zero', 'slt(V + W, 0)', 'W != 0', 'W & ~smin == 0 and V & smin == 0', 'no', '`W` is only ever the sign bit; the same for `|` and `^`')
same('andcompare', 'zext(V, N) & P == 0', 'V & trunc(P, n) == 0')
same('andcompare', 'cut(V, k, m) & trunc(c, m) == 0', 'V & zext(trunc(c, m), n) << k == 0', 'k + m <= n', 'no', '`test ah, 4`')
same('shiftcompare', 'V >> i == c', 'V == c << i', 'V & low(i) == 0 and c << i >> i == c')
same('shiftcompare', 'V >> i == c', 'V & ~low(i) == c << i', 'c << i >> i == c and i < n')
same('shiftcompare', 'V << i == c', 'V & low(n - i) == c >> i', 'c >> i << i == c and i < n')
same('orcompare', 'V | W == 0', '(V == 0) & (W == 0)', '', 'no', '`!=` with `|`. If nothing else reads it')
same('sborrow', 'sborrow(V, W) != slt(V - W, 0)', 'slt(V, W)', '', 'other', '`jl`: `anew` makes it of the compare')
same('sborrow', 'sborrow(V, W) == slt(V - W, 0)', 'sle(W, V)', '', 'other')
same('sborrow', 'sborrow(V, zero(n))', 'no')
same('scarry', 'scarry(V, c) != slt(V + c, 0)', 'slt(V, -c)', 'c != smin')
same('scarry', 'scarry(V, zero(n))', 'no')
same('carryelim', 'carry(V, c)', '-c <= V', 'c != 0')
same('carryelim', 'carry(V, zero(n))', 'no')
same('', 'V + W < V', 'carry(V, W)', '', 'no', 'how C asks for a carry; `add`, `adc` has it')
same('lzcountshiftbool', 'lz(V) >> i', 'zext(V == 0, n)', 'n == pow2(i).v', 'no', '`lzcnt`, `shr 5`')

section('Two comparisons of one value')
same('lessequal', '(V < W) | (V == W)', 'V <= W', '', 'no', 'the same with `slt`')
same('lessequal', '(V < W) | (V != W)', 'V != W')
same('lessnotequal', '(V <= W) & (V != W)', 'V < W', '', 'no', 'the same with `sle`')
same('rangemeld', '(V < c) & (V < d)', 'V < d', 'd <= c', 'no', '`rangemeld` finds every pair that is one comparison: both as ranges on a circle, cut or joined, and the result written as one')
same('rangemeld', '(V < c) | (V < d)', 'V < c', 'd <= c')
same('rangemeld', '(V == c) | (V < c)', 'V <= c')
same('rangemeld', '(c < V) & (V != c + 1)', 'c + 1 < V', 'c != -1')
same('rangemeld', '(V < c) & (V == d)', 'V == d', 'd < c')
same('', '(c <= V) & (V < d)', 'V - c < d - c', 'c <= d', 'other', 'not in Ghidra. Compilers make the right side; readers want the left')
for less, equal, sign in (('V < W', 'V <= W', ''), ('slt(V, W)', 'sle(V, W)', ' signed')):
    back = {'V < W': ('W < V', 'W <= V'), 'slt(V, W)': ('slt(W, V)', 'sle(W, V)')}[less]
    t = f'three({less}, {equal}, n)'
    same('threewaycomp', f'{t} == 0', 'V == W', 'n > 1', 'no', '`<=>`' + sign)
    same('threewaycomp', f'{t} == 1', less, 'n > 1')
    same('threewaycomp', f'slt({t}, 0)', back[0], 'n > 1')
    same('threewaycomp', f'slt({t}, 1)', back[1], 'n > 1')
    same('threewaycomp', f'slt(zero(n), {t})', less, 'n > 1')

section('Truth values')
same('booleannegate', 'A == 0', '~A', '', 'yes')
same('booleannegate', 'A == 1', 'A', '', 'yes')
same('trivialbool', 'A & 1', 'A', '', 'part', '`anew` in `together`, not in `and`. `A & 0`, `A | 0`, `A | 1` as one expects')
same('trivialbool', 'A ^ 1', '~A', '', 'yes')
same('bxor2notequal', 'A ^ C', 'A != C')
same('boolnegate', '~(V < W)', 'W <= V', '', 'yes', 'and so on for all six, `slt` and `sle`')
same('notdistribute', '~(A & C)', '~A | ~C')
same('notdistribute', '~(A | C)', '~A & ~C')
same('booleandedup', '(A & C) | (A & D)', 'A & (C | D)')
same('booleandedup', '(A | C) & (A | D)', 'A | (C & D)')
same('booleandedup', '(A & C) & (~A & D)', 'no')
same('booleandedup', '(A | C) | (~A | D)', 'yes')
same('booleandedup', '(A | C) | (~A & D)', 'A | (C | D)')
same('booleanundistribute', '(A & C) != (A & D)', 'A & (C != D)')
same('booleanundistribute', '(A | C) != (A | D)', '~A & (C != D)')
same('boolzext', '-zext(A, n) == 0', '~A', '', 'part', '`sbb eax, eax`')
same('boolzext', '-zext(A, n) == -1', 'A')
same('boolzext', '-zext(A, n) + 1', 'zext(~A, n)', '', 'no', '`sbb`, `inc`')
same('boolzext', '-zext(A, n) & -zext(C, n)', '-zext(A & C, n)', '', 'no', 'the same for `|` and `^`')
same('', '-zext(A, n) & c', 'pick(A, c, zero(n))', '', 'no', 'not in Ghidra: `sbb`, `and`')
same('', '(-zext(A, n) & c) + d', 'pick(A, c + d, d)', '', 'no', 'not in Ghidra: `setcc` or `sbb`, `and`, `add`')
same('popcountboolxor', 'trunc(pop((zext(A, n) << 1) | zext(C, n)), 1)', 'A ^ C', 'n > 1', 'no', 'parity of two bits, wherever they are')

section('Divisions')
same('divtermadd2', '(W + (V - W >> 1)) >> i', 'cut(zext(V, M) * (zext(c, M) + pow2(n, M)), n + 1 + i, n)', 'W == cut(zext(V, N) * zext(c, N), n, n)', 'no', 'a factor of one bit more than the register; then `divopt`')
same('divtermadd', 'sar(cut(sext(V, N) * sext(c, N), n, n) + V, i)', 'cut(sar(sext(V, M) * (sext(c, M) + pow2(n, M)), n + i), 0, n)', 'slt(c, 0)', 'no', 'the same with a sign')
same('', '(V // d) * d', 'V - V % d', 'd != 0', 'other')
same('divchain', '(V // c) // d', 'V // (c * d)', 'c != 0 and d != 0 and c.v * d.v < 1 << n')
same('divchain', '(V >> i) // d', 'V // (d << i)', 'd != 0 and i < n and d << i >> i == d')
same('divchain', 'sdiv(sdiv(V, c), d)', 'sdiv(V, c * d)', 'c != 0 and d != 0 and signed(c * d) == signed(c) * signed(d) and not (V == smin and (c == -1 or c * d == -1))')
same('positivediv', 'sdiv(V, W)', 'V // W', 'W != 0 and sle(0, V) and sle(0, W)', 'no', 'the same for `srem`')
same('signdiv2', 'sar(V - sar(V, n - 1), 1)', 'sdiv(V, pow2(1))', 'n > 2')
same('', 'sar(V + (sar(V, n - 1) >> n - i), i)', 'sdiv(V, pow2(i))', '0 < i < n - 1', 'no', 'not in Ghidra as one rule: what compilers make of `/ 8`')
same('', 'sar(V + (sar(V, n - 1) & low(i)), i)', 'sdiv(V, pow2(i))', '0 < i < n - 1', 'no', 'the same with `cdq`, `and`')
same('', 'sar(pick(slt(V, 0), V + low(i), V), i)', 'sdiv(V, pow2(i))', '0 < i < n - 1', 'no', 'the same with `cmovns`')
same('', 'V - (V + (sar(V, n - 1) >> n - i) & -pow2(i))', 'srem(V, pow2(i))', '0 < i < n - 1')
same('', 'V - (V + (sar(V, n - 1) & low(i)) & -pow2(i))', 'srem(V, pow2(i))', '0 < i < n - 1')
same('', '(V + (sar(V, n - 1) & low(i)) & low(i)) - (sar(V, n - 1) & low(i))', 'srem(V, pow2(i))', '0 < i < n - 1')
same('', 'sar(V + (V >> n - 1), 1)', 'sdiv(V, pow2(1))', 'n > 2', 'no', 'with `shr` instead of `sar`')
same('', 'V - (V + (V >> n - 1) & -pow2(1))', 'srem(V, pow2(1))', 'n > 2')
same('signnearmult', '(V + (sar(V, n - 1) >> n - i)) & -pow2(i)', 'sdiv(V, pow2(i)) * pow2(i)', '0 < i < n - 1')
same('modopt', 'V - (V // d) * d', 'V % d', 'd != 0')
same('modopt', 'V - sdiv(V, d) * d', 'srem(V, d)', 'd != 0')
same('signmod2nopt', '(V + (sar(V, n - 1) >> n - i) & low(i)) - (sar(V, n - 1) >> n - i)', 'srem(V, pow2(i))', '0 < i < n - 1')
same('signmod2opt', '(V - sar(V, n - 1) & 1) + sar(V, n - 1)', 'srem(V, pow2(1))', 'n > 2')
same('signmod2nopt2', 'V - (pick(slt(V, 0), V + low(i), V) & -pow2(i))', 'srem(V, pow2(i))', '0 < i < n - 1')
same('', 'V % pow2(i)', 'V & low(i)', 'i < n', 'other', 'the left side is what the source said, the right one what compilers make')
same('signform2', 'sar(cut(sext(V, N) * zext(c, N), n, n), n - 1)', 'sar(V, n - 1)', 'c != 0')

section('Not true for every value')
wrong('scarry', 'scarry(V, c) != slt(V + c, 0)', 'slt(V, -c)', '', '**Ghidra does it.** For the smallest number as `c`, for which `-c` is `c`. Ghidra looks for it only if the constant comes first')
wrong('signform2', 'sar(cut(sext(V, N) * zext(W, N), n, n), n - 1)', 'sar(V, n - 1)', '', '**Ghidra does it.** For a `W` of 0: the product has no sign then')
wrong('', '(V + W) >> i', 'V >> i', 'W >> i == 0', 'a trap beside `shiftbitops`, because the lower bits carry')
wrong('', 'V < c + 1', 'V <= c', '', 'a trap beside `intlessequal`: for the greatest `c`')

ENV = dict(zext=zext, sext=sext, cut=cut, trunc=trunc, join=join, sar=sar, slt=slt, sle=sle, sdiv=sdiv, srem=srem, pop=pop, lz=lz, carry=carry, scarry=scarry, sborrow=sborrow, pick=pick,
           three=three, signed=signed, min=min, yes=B(1, 1), no=B(0, 1))
def compiled(a, b, when):
    letters = sorted(set(re.findall(r'\b[A-Zcdijkmn]\b', ' '.join((a, b, when)))) - {'n', 'N', 'M'})
    env = dict(ENV); exec('N = n = M = 0', env)
    f = lambda t: eval(f'lambda {", ".join(letters)}: {t}', env)
    return letters, env, f(when or 'True'), f(a), f(b)
def widths(env, n):
    env.update(n=n, N=2 * n, M=4 * n, zero=lambda w: B(0, w), ones=lambda w: B(-1, w), low=lambda i, w=n: B((1 << i) - 1, w), pow2=lambda i, w=n: B(1 << i, w), smin=B(1 << n - 1, n), smax=B((1 << n - 1) - 1, n))
def values(x, n):
    """All values that a letter stands for."""
    if x in 'ijk': return range(0, n + 2)
    if x == 'm': return range(1, n)
    w = 1 if x in 'ACD' else 2 * n if x == 'P' else n
    return [B(v, w) for v in range(1 << w)]
def draw(x, n, r):
    if x in 'ijk': return r.randrange(0, n + 1)
    if x == 'm': return r.randrange(1, n)
    w = 1 if x in 'ACD' else 2 * n if x == 'P' else n
    v = r.getrandbits(w); how = r.randrange(8)
    if how == 0: v = r.choice((0, 1, 2, (1 << w) - 1, 1 << w - 1, (1 << w - 1) - 1))
    if how == 1: v &= r.getrandbits(w) & r.getrandbits(w)
    if how == 2: v = (1 << r.randrange(w + 1)) - 1
    if how == 3: v = -(1 << r.randrange(w))
    if how == 4: v >>= r.randrange(w)
    if how == 5: v = 1 << r.randrange(w)
    return B(v, w)
def agree(a, b): return a.v == b.v and a.n == b.n
def judge(rule, a, b, when):
    try: return tested(a, b, when)
    except Exception as e: return -1, 0, f'{type(e).__name__}: {e}'
def tested(a, b, when):
    """How many cases were tried in small widths and at random, and one in which both sides differ."""
    letters, env, ok, left, right = compiled(a, b, when); tried = drawn = 0
    many = sum(1 for x in letters if x not in 'ACD') + ('P' in letters)
    for n in (2, 3) if many >= 4 else (3, 4):
        widths(env, n)
        for case in itertools.product(*(values(x, n) for x in letters)):
            if not ok(*case): continue
            tried += 1
            if not agree(left(*case), right(*case)): return tried, drawn, (n, dict(zip(letters, case)), left(*case), right(*case))
    r = random.Random(a + b)
    for n in (8, 16, 32, 64):
        widths(env, n)
        for _ in range(3000):
            case = [draw(x, n, r) for x in letters]
            if not ok(*case): continue
            drawn += 1
            if not agree(left(*case), right(*case)): return tried, drawn, (n, dict(zip(letters, case)), left(*case), right(*case))
    return tried, drawn, None

def divisor(n, y, bits):
    """`divisor_of` of pkg/rules/divide.blood: the d with x * y >> n == x / d for every x of `bits` bits, or 0."""
    if y <= 1: return 0
    q, r = divmod(1 << n, y - 1)
    if y - 1 < q: return 0
    extra = 0
    if r >= q:
        q += 1; r = r - (y - 1) + q
        if r >= q: return 0
        extra = q
    return 0 if (1 << n) // (extra + q - r) <= (1 << bits) - 1 else q
def magic():
    """Whether that is right, for every factor and shift of small widths; and how many divisions by a constant it finds."""
    found = 0
    for bits in (3, 4, 5, 6):
        for y in range(1 << bits + 1):
            for n in range(bits, 2 * bits + 2):
                d = divisor(n, y, bits)
                if not d: continue
                found += 1
                for x in range(1 << bits):
                    if x * y >> n != x // d: return f'{x} * {y} >> {n} is not {x} / {d}'
    for bits in (3, 4, 5, 6):
        for y in range(1 << bits + 1):
            for n in range(bits, 2 * bits + 2):
                # With a sign: one bit less, and one too low for negative numbers.
                d = divisor(n, y, bits - 1)
                if d and d < 1 << bits - 1:
                    for x in range(-(1 << bits - 1), 1 << bits - 1):
                        if (x * y >> n) + (x < 0) != quotient(x, d): return f'{x} * {y} >> {n} is not {x} / {d}, with a sign'
    return found if found > 100 else 'nearly nothing found'

PAGE = '''# What the rules know about expressions

For whoever makes expressions in a normal form, first of all `anew`. Every line stands for one or more of the rules in `pkg/rules`; the exact engine does them
as rewriting, but they are as true when a value is made. **Written by `tools/oracle/rules/identities.py --write`. Do not edit it here: the lines there are at
the same time the program that checks them.**

**Checked** for all values of 3 and 4 bits (2 and 3, if a line has many letters), and for {drawn:,} drawn ones of 8, 16, 32 and 64 bits: {count} identities hold,
{wrong} are wrong and have a case that shows it.

## How to read it

| | |
|---|---|
| `V W X` | any values of `n` bits. `N` is twice and `M` four times that |
| `c d`, `P` | constants of `n` and of `N` bits |
| `A C D`, `yes`, `no` | truth values, 1 bit. `&`, `\\|`, `~` between them are and, or, not |
| `i j k m` | counts of bits |
| `<`, `<=`, `//`, `%`, `>>` | without a sign |
| `slt`, `sle`, `sdiv`, `srem`, `sar` | with a sign |
| `cut(V, k, m)`, `trunc(V, m)` | `m` bits from bit `k` on, or from bit 0 on |
| `join(V, W)` | `V` above `W` |
| `low(i)`, `pow2(i)`, `ones(n)`, `zero(n)`, `smin`, `smax` | the lowest `i` bits, 2 to the `i`, all bits, none, the smallest and the greatest number with a sign |
| `pop`, `lz`, `carry`, `scarry`, `sborrow` | bits set, zeros at the top, and what `add` and `sub` say about a carry and an overflow |

A condition such as `V & ~c == 0` is about bits that *can* be set. Ghidra keeps such a mask for each value (`nzm`); most conditions below need nothing else.
`&`, `|` and `^` bind tighter than a comparison here, other than in C.

The column `anew` says in how many of up to 40 cases the makers of values in `pkg/anew` gave **one value for both sides** on {date}, by running them
(`tools/oracle/anew/forms.sh`): *yes*, always; *no*, never. That is not a list of what is missing: some lines are not wanted, because a reader sees more in the longer form, such
as an index in `(v >> 1) * 2`, and some never occur. `-`: not with whole bytes.

'''
AFTER = '''## A product and a shift instead of a division

`divopt` turns `cut(zext(V, N) * c, k, m) >> i` into `V // d`. With `s` = `k + i` bits thrown away and `b` the bits that `V` can have, `divisor_of` in
`pkg/rules/divide.blood` finds `d`, or says that there is none:

1. `q, r = divmod(2^s, c - 1)`. No if `c - 1 < q`.
2. If `r >= q`: `q = q + 1`, `r = r - (c - 1) + q`, `extra = q`; no if still `r >= q`. Otherwise `extra = 0`.
3. No if `2^s // (extra + q - r) < 2^b`. Else `d = q`.

With `sext`, take `b` one less; the product then gives `sdiv(V, d)` for `V >= 0` and one less for `V < 0`. Compilers add the sign bit, and that addition goes with
it: `cut(...) - sar(V, n - 1)` is `sdiv(V, d)`. Checked for all factors, shifts and values of 3 to 6 bits: {magic} of them are divisions, and each is the right
one. **It needs the bits that `V` can have**, because the same factor stands for another divisor, or none, if `V` is longer.

A factor of one bit more than the register (`/ 7` without a sign) comes as `divtermadd2` above.

## What is not an identity

These rules need to know who reads a value, or the graph. In an engine that makes values once they belong to a walk from the readers, not to the maker.

| Rules | What they do | What they need |
|---|---|---|
| `orconsume`, `andmask`, `subvar_*`, `subfloat_convert` | A value is made on fewer bits, down to one | Which bits are read. `subvar` follows a small value through moves, masks, shifts, sums, merges and calls, and makes all of it small, or nothing |
| `pullsub_multi`, `pullsub_indirect`, `splitflow`, `push_multi` | A part goes up through a merge, an operation down through it | That all readers take a part; that both ways do the same |
| `multicollapse` | `merge(V, V)` and loops that only hand on `V` are `V` | Merges that feed each other, as a whole |
| `conditionalmove`, `orpredicate` | `if (a) x = 0 else x = 1` to a value | The two blocks do nothing else |
| `int2floatcollapse`, `unsigned2float` | The two ways a compiler converts a number of 8 bytes without a sign | A branch on its sign. Without that, `T + T` for `T = FLOAT((V >> 1) \\| (V & 1))` is not the conversion of an odd `V` below 2^53 |
| `doublein`, `doubleout`, `doubleload`, `doublestore`, `split*` | Two halves are one value, or one is several fields | Pairs of loads and stores side by side with nothing between; types |
| `floatsign` | `V & 0x7fff...` is `ABS(V)`, `V ^ 0x8000...` is `-V` | True for every pattern of bits; only when a floating point operation is next to it, it should be shown so |
| `ptrarith`, `ptraddundo`, `ptrsubundo`, `structoffset0`, `pushptr` | Sums to array elements and fields | Types |

**Not to be taken over by an engine that must not be wrong**, beside the lines marked above:

- `ignorenan` drops `isnan(V)` next to a comparison of `V`. For a NaN that is another answer.
- `floatcast` makes one conversion of two. `V` from 4 to 8 bytes and back is `V`. But a number of 8 bytes to `double` and then to `float` is rounded twice, and that is not always what
  one conversion gives: 2^62 + 2^38 + 1 becomes 2^62 instead of 2^62 + 2^39; and to `float` and then to `double` has lost bits that one conversion keeps, but for that Ghidra has a condition.
- Conversions between types of numbers are not checked here at all.
'''
def control():
    """Whether every condition is needed: without it the line has to fail, or not to work at all."""
    lines = [x for x in LIST if x[4]]
    with __import__('concurrent.futures').futures.ProcessPoolExecutor(8) as pool: got = list(pool.map(judge, *zip(*((x[1], x[2], x[3], '') for x in lines)), chunksize=1))
    idle = [x for x, g in zip(lines, got) if g[2] is None]
    for x in idle: print('holds without its condition:', f'{x[1] or "-"}: {x[2]} -> {x[3]} if {x[4]}')
    # And the other side of a line is not that of the next one.
    pairs = [(x, y) for x, y in zip(LIST, LIST[1:]) if x[3] != y[3]]
    with __import__('concurrent.futures').futures.ProcessPoolExecutor(8) as pool: got = list(pool.map(judge, *zip(*((x[1], x[2], y[3], x[4]) for x, y in pairs)), chunksize=1))
    for (x, y), g in zip(pairs, got):
        if g[2] is None: print('the next line would do as well:', x[2], '->', y[3])
    print(f'{len(lines)} conditions left out: {len(lines) - len(idle)} noticed; {len(pairs)} wrong results: {sum(1 for g in got if g[2] is not None)} noticed')
    return 0
def main():
    if '--control' in sys.argv: return control()
    args = [x for x in sys.argv[1:] if x != '--write']; bad = held = shown = total = 0
    from concurrent.futures import ProcessPoolExecutor
    todo = [x for x in LIST if not args or x[1] in args]
    with ProcessPoolExecutor(int(os.environ.get('JOBS', '8'))) as pool: got = list(pool.map(judge, *zip(*((x[1], x[2], x[3], x[4]) for x in todo)), chunksize=1))
    for (_, rule, a, b, when, _, _, is_wrong), (tried, drawn, case) in zip(todo, got):
        total += drawn; text = f'{rule or "-"}: {a} -> {b}' + (f' if {when}' if when else '')
        if tried < 0: bad += 1; print('CANNOT BE WORKED OUT:', text, '\n   ', case)
        elif tried == 0: bad += 1; print('never tried:', text)
        elif is_wrong:
            if case: shown += 1; print('wrong, as said:', text, '\n   ', case)
            else: bad += 1; print('SAID TO BE WRONG, BUT HOLDS:', text)
        elif case: bad += 1; print('DOES NOT HOLD:', text, '\n   ', case)
        else:
            held += 1
            if drawn == 0: print('only in small widths:', text)
    found = magic()
    if isinstance(found, str): bad += 1; print('divisor:', found)
    print(f'{held} hold, {shown} are wrong as said, {bad} bad; {total:,} cases drawn; {found} divisions')
    if '--write' in sys.argv and not bad and not args:
        import datetime
        out = [PAGE.format(drawn=total, count=held, wrong=shown, date=os.environ.get('DATE') or datetime.date.today().isoformat())]
        # What forms.sh has found out.
        known = {}
        for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'anew.txt')):
            count, text = l.rstrip('\n').split('\t', 1); one, _, cases = count.partition('/'); known[text] = '-' if not cases else 'yes' if one == cases else 'no' if one == '0' else count
        cell = lambda t: '`' + t.replace('|', '\\|') + '`' if t else ''
        for name in dict.fromkeys(x[0] for x in LIST):
            rows = [x for x in LIST if x[0] == name]; last = name.startswith('Not true')
            out.append(f'## {name}\n\n| Rule | From | To | If |' + (' Wrong for |' if last else ' `anew` | |') + '\n|---|---|---|---|---|' + ('' if last else '---|') + '\n')
            for _, rule, a, b, when, anew, note, _ in rows: out.append(f'| {rule} | {cell(a)} | {cell(b)} | {cell(when)} | ' + (note.replace('|', '\\|') if last else f'{known.get((rule or "-") + ": " + a + " -> " + b + (" if " + when if when else ""), "?")} | ' + note.replace('|', '\\|')) + ' |\n')
            out.append('\n')
        out.append(AFTER.replace('{magic}', str(found)))
        open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../docs/IDENTITIES.md'), 'w').write(''.join(out))
    return 1 if bad else 0
if __name__ == '__main__': sys.exit(main())
