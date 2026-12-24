#!/usr/bin/env python3
"""halves.py [COUNT=2000] [SEED=1] [BLOCKS=12] [SHOW=3]: values that are put together of pieces. Makes functions of machine code from random flow graphs with loops, whose steps
write 1, 2, 4, 8 or 16 bytes to a few places of the frame, to general registers and to xmm registers, copy them, and read more or fewer of them at once; on many ways a part has
never been put there. $TMP/anew makes C of them, g++ compiles it, and both are run, the machine code itself and the C, with the same answers to every question. They have to call the
same functions with the same numbers in the same order, and to leave the same bytes behind a1 at every call.
Which bytes nobody has put anywhere is said by a small model of the instructions, which goes the same way and marks every byte; they do not count, and what comes after a branch on
them neither. What a call leaves in the registers that it may use is nobody's too. The model is checked: where a byte is somebody's, it has to be what the machine code really has.
Four parts side by side. Prints totals and the smallest that are different. Exit status 1 if there is one, or if the engine stopped at one. PROG=FILE is another program than
$TMP/anew. RUNS=8 per function. KIND=0 only general registers and the frame, 1 with bytes and words, 2 with xmm registers; without it all three. OUT=DIR keeps all that differ,
SMALL=1 takes away from those that are shown whatever is not needed for the mistake."""
import os, random, re, struct, subprocess, sys, tempfile
REG = {'a': 0, 'b': 3, 'd': 7, 'p': 5}; KEPT = ['b', 'd', 'p']                                      # rax, rbx, rdi, rbp; rsi is a1
# Where the model keeps things, by bytes: general registers, xmm registers, the frame from rsp + 0x20 on, what a1 points to.
G = lambda reg: 8 * REG[reg]
X = lambda x: 128 + 16 * x
def P(at): return (384 if at[0] == 'f' else 512) + at[1]
# A step is (name, bytes of code, what it does, the function it calls). What it does: ('m', to, from, n) moves, ('z', to, n) zeros, ('x', to, from, n, all) moves n and sets the rest of `all` to zero.
def mem(reg, at): return bytes([0x44 | reg << 3, 0x24, 0x20 + at[1]] if at[0] == 'f' else [0x46 | reg << 3, at[1]])      # [rsp + 0x20 + at] or [rsi + at]
def both(to, of): return bytes([0xc0 | to << 3 | of])
B = lambda *x: bytes(x)
WIDE = {1: B(0x40), 2: B(0x66, 0x40), 4: B(), 8: B(0x48)}
def load(n, reg, at): return (f'{reg}{n} = {at}', WIDE[n] + B(0x8a if n == 1 else 0x8b) + mem(REG[reg], at), [('x', G(reg), P(at), 4, 8) if n == 4 else ('m', G(reg), P(at), n)])
def store(n, at, reg): return (f'{at} = {reg}{n}', WIDE[n] + B(0x88 if n == 1 else 0x89) + mem(REG[reg], at), [('m', P(at), G(reg), n)])
def move(n, to, of): return (f'{to}{n} = {of}', WIDE[n] + B(0x88 if n == 1 else 0x89) + both(REG[of], REG[to]), [('x', G(to), G(of), 4, 8) if n == 4 else ('m', G(to), G(of), n)])
def zero(n, at): return (f'{at} = 0 ({n})', WIDE[n] + B(0xc6 if n == 1 else 0xc7) + mem(0, at) + bytes(min(n, 4)), [('z', P(at), n)])
def extend(reg, n, at): return (f'{reg} = zx {n} {at}', B(0x40, 0x0f, 0xb6 if n == 1 else 0xb7) + mem(REG[reg], at), [('x', G(reg), P(at), n, 8)])
VL = {'ss': (B(0xf3, 0x0f, 0x10), 4), 'sd': (B(0xf2, 0x0f, 0x10), 8), 'q': (B(0xf3, 0x0f, 0x7e), 8), 'lps': (B(0x0f, 0x12), 8), 'hps': (B(0x0f, 0x16), 8), 'ups': (B(0x0f, 0x10), 16), 'ddup': (B(0xf2, 0x0f, 0x12), 8)}
def vload(op, x, at):
    code, n = VL[op]; do = [('x', X(x), P(at), n, 16)] if op in ('ss', 'sd', 'q') else [('m', X(x) + 8 * (op == 'hps'), P(at), n)] + ([('m', X(x) + 8, P(at), 8)] if op == 'ddup' else [])
    return (f'x{x} = {op} {at}', code + mem(x, at), do)
VS = {'ss': (B(0xf3, 0x0f, 0x11), 4), 'sd': (B(0xf2, 0x0f, 0x11), 8), 'q': (B(0x66, 0x0f, 0xd6), 8), 'lps': (B(0x0f, 0x13), 8), 'hps': (B(0x0f, 0x17), 8), 'ups': (B(0x0f, 0x11), 16)}
def vstore(op, at, x): code, n = VS[op]; return (f'{at} = {op} x{x}', code + mem(x, at), [('m', P(at), X(x) + 8 * (op == 'hps'), n)])
VR = {'ss': (B(0xf3, 0x0f, 0x10), [(0, 0, 4)]), 'sd': (B(0xf2, 0x0f, 0x10), [(0, 0, 8)]), 'aps': (B(0x0f, 0x28), [(0, 0, 16)]), 'unpcklpd': (B(0x66, 0x0f, 0x14), [(8, 0, 8)]), 'lhps': (B(0x0f, 0x16), [(8, 0, 8)]), 'hlps': (B(0x0f, 0x12), [(0, 8, 8)]),
      'ddup': (B(0xf2, 0x0f, 0x12), [(0, 0, 8), (8, 0, 8)])}
T = 496                                                                                              # Room for one xmm register.
def vmove(op, x, y):
    if op == 'unpcklps': return (f'x{x} unpcklps x{y}', B(0x0f, 0x14) + both(x, y), [('m', T, X(y), 16), ('m', X(x) + 8, X(x) + 4, 4), ('m', X(x) + 4, T, 4), ('m', X(x) + 12, T + 4, 4)])
    code, l = VR[op]; return (f'x{x} {op} x{y}', code + both(x, y), [('m', T, X(y), 16)] + [('m', X(x) + p, T + q, n) for p, q, n in l])
def shift(x, k, up): return (f'x{x} {"pslldq" if up else "psrldq"} {k}', B(0x66, 0x0f, 0x73, 0xc0 | (7 if up else 3) << 3 | x, k), [('m', T, X(x), 16)] + ([('m', X(x) + k, T, 16 - k), ('z', X(x), k)] if up else [('m', X(x), T + k, 16 - k), ('z', X(x) + 16 - k, k)]))
def vzero(x): return (f'x{x} = 0', B(0x0f, 0x57) + both(x, x), [('z', X(x), 16)])
def insert(x, j, reg=None, at=None): return (f'x{x} pinsrw {j} {reg or at}', B(0x66, 0x0f, 0xc4) + (both(x, REG[reg]) if reg else mem(x, at)) + B(j), [('m', X(x) + 2 * j, G(reg) if reg else P(at), 2)])
def across(n, x, reg, back): return (f'{reg}{n} = x{x}' if back else f'x{x} = {reg}{n}', B(0x66) + WIDE[n] + B(0x0f, 0x7e if back else 0x6e) + both(x, REG[reg]), [('x', G(reg), X(x), n, 8) if back else ('x', X(x), G(reg), n, 16)])
def call(n, i, reg): return (f'call{n} {i} {reg}', WIDE[n] + B(0x89) + both(REG[reg], 2) + B(0xb9) + struct.pack('<I', i), [], 0x20020 if n == 8 else 0x20000, i, REG[reg])
def new(n, i): return (f'a{n} = new {i}', B(0xb9) + struct.pack('<I', i), [], 0x20030 if n == 8 else 0x20010, i, 0)
# Ends: ('go', to), ('ret',), ('if', id, no, yes): asked; ('test', reg, zero, other). Only a question may lead back, so that no loop is silent.
def make(r, most):
    n = r.randint(2, r.choice([4, 6, 8, most])); far = r.choice([2, 3, 4]); back = r.choice([0, 0.2, 0.4]); ids = iter(range(1, 10**6)); blocks = []; base = [0, 0, 16, 32][:r.randint(1, 4)]; busy = r.choice([0.5, 0.7, 0.85]); mean = r.choice([0.1, 0.5])
    kind = int(os.environ['KIND']) if os.environ.get('KIND') else r.randrange(3); sizes = [4, 8, 8] if kind == 0 else [1, 1, 2, 2, 4, 8]; regs = r.choice([KEPT, ['b', 'b', 'a'], ['a', 'b', 'd', 'p']]); xs = r.choice([[0], [0, 1], [0, 1, 6], [6]])
    def place(n): return ('f', r.choice(base) + n * r.randrange(16 // n))
    def behind(n): return ('m', r.randrange(0, 65 - n, min(n, 4) if n < 16 else 8))
    def some(n): return place(n) if r.random() < 0.6 else behind(n)
    def fresh(n=None): reg = r.choice(regs); a = new(n or r.choice([4, 8]), next(ids)); return [a] if reg == 'a' else [a, move(int(a[0][1]), reg, 'a')]
    def general():
        k = r.random(); reg = r.choice(regs); n = r.choice(sizes)
        if k < 0.25: return [store(n, place(n), reg)]
        if k < 0.33: return [zero(n, place(n))]
        if k < 0.55: return [load(n, reg, some(n))]
        if k < 0.60 and kind: return [extend(reg, r.choice([1, 2]), some(2))]
        if k < 0.68: return [move(n, reg, r.choice(regs))]
        if k < 0.82: return [call(r.choice([4, 8, 8]), next(ids), reg)]
        if k < 0.92: return fresh()
        return [store(n, behind(n), reg)]
    def vector():
        k = r.random(); x = r.choice(xs); y = r.choice(xs)
        if k < 0.38: op = r.choice(list(VL) + ['lps', 'hps']); return [vload(op, x, some(VL[op][1]))]
        if k < 0.55: op = r.choice(list(VS) + ['ups', 'ups']); return [vstore(op, some(VS[op][1]), x)]
        if k < 0.75: return [vmove(r.choice(list(VR) + ['unpcklps']), x, y)]
        if k < 0.80: return [shift(x, r.choice([2, 4, 8, 8, 12]), r.random() < 0.4)]
        if k < 0.84: return [vzero(x)]
        if k < 0.90: return [insert(x, r.randrange(8), r.choice(regs)) if r.random() < 0.5 else insert(x, r.randrange(8), None, some(2))]
        return [across(r.choice([4, 8]), x, r.choice(regs), r.random() < 0.5)]
    def wide():                                                                                      # 8 or 16 bytes at once, through xmm0.
        op = r.choice(['q', 'ups', 'ups']); size = 8 if op == 'q' else 16; a, b = r.choice([(place, place), (place, behind), (behind, place)]); return [vload(op, 0, a(size)), vstore(op, b(size), 0)]
    def step(): return wide() if r.random() < (0.25 if kind < 2 else 0.05) else vector() if kind == 2 and r.random() < 0.65 else general()
    for i in range(n):
        ahead = lambda: min(n - 1, i + 1 + r.randrange(far)); steps = [y for _ in range(r.randrange(4)) for y in step()] if i == 0 and r.random() > mean else []
        while r.random() < busy and len(steps) < 8: steps += step()
        k = r.random()
        if i == n - 1 or k < 0.06: end = ('ret',)
        elif k < 0.25: end = ('go', ahead())
        elif k < 0.35:
            # Only what somebody has put there is asked about: a way that hangs on anything else says nothing.
            reg = r.choice(regs); end = ('test', reg, ahead(), ahead()); steps += fresh(8) if r.random() < 0.5 else [load(8, reg, behind(8))]; reg = steps[-1][0][0]; end = ('test', reg) + end[2:]
        else: end = ('if', next(ids)) + tuple(r.randint(0, i) if r.random() < back else ahead() for _ in '12')
        blocks.append((steps, end))
    # What is in the places and registers shows at last.
    o = r.choice(base); reg = r.choice(regs); x = r.choice(xs)
    last = [[vload('ups', 0, ('f', o)), vstore('ups', ('m', 0), 0)], [load(8, 'b', ('f', o + 8)), call(8, next(ids), 'b')], [load(8, 'b', ('f', o)), load(8, 'd', ('f', o + 8)), call(8, next(ids), 'd'), call(8, next(ids), 'b')], [call(8, next(ids), reg)], [store(8, ('m', 8), reg)]]
    blocks[-1] = (blocks[-1][0] + (r.choice([[vstore('ups', ('m', 0), x)], [vstore('sd', ('m', 16), x)], last[0]]) if kind == 2 else r.choice(last)), ('ret',))
    return blocks

def assemble(r, blocks):
    n = len(blocks); order = list(range(1, n)); r.random() < 0.3 and r.shuffle(order); order = [0] + order; code = bytearray(); at = {}; fix = []; b = lambda *x: code.extend(x)
    def go(op, to, far=0): b(*op); fix.append((len(code), to, far)); code.extend(b'\0\0\0\0')
    six = any('x6' in s[0] for steps, _ in blocks for s in steps)
    b(0x53, 0x56, 0x57, 0x55, 0x48, 0x83, 0xec, 0x68, 0x48, 0x89, 0xce, 0x48, 0x89, 0xd3, 0x4c, 0x89, 0xc7, 0x48, 0x89, 0xd5)            # push rbx, rsi, rdi, rbp; sub rsp,0x68; mov rsi,rcx; mov rbx,rdx; mov rdi,r8; mov rbp,rdx
    if six: b(0x0f, 0x29, 0x74, 0x24, 0x50)                                                                                 # movaps [rsp+0x50],xmm6
    for pos, i in enumerate(order):
        at[i] = len(code); steps, end = blocks[i]; after = order[pos + 1] if pos + 1 < n else None
        for s in steps:
            code.extend(s[1])
            if len(s) > 3: go([0xe8], None, s[3] - 0x1000)
        if end[0] == 'ret':
            if six: b(0x0f, 0x28, 0x74, 0x24, 0x50)
            b(0x48, 0x83, 0xc4, 0x68, 0x5d, 0x5f, 0x5e, 0x5b, 0xc3); continue
        if end[0] == 'go':
            if end[1] != after: go([0xe9], end[1])
            continue
        if end[0] == 'if': b(0xb9); code.extend(struct.pack('<I', end[1])); go([0xe8], None, 0x20010 - 0x1000); b(0x85, 0xc0)
        else: b(0x48, 0x85, 0xc0 | REG[end[1]] * 9)
        no, yes = end[2:]
        if yes == after: go([0x0f, 0x84], no)
        else:
            go([0x0f, 0x85], yes)
            if no != after: go([0xe9], no)
    for p, to, far in fix: code[p:p + 4] = struct.pack('<i', (at[to] if to is not None else far) - (p + 4))
    return bytes(code)
def modelled(blocks):
    """The same for the model, as numbers: what, and four more."""
    out = []; at = {}; fix = []
    for i, (steps, end) in enumerate(blocks):
        at[i] = len(out)
        for s in steps:
            for d in s[2]: out.append((1, d[1], d[2], d[3], 0) if d[0] == 'm' else (2, d[1], 0, d[2], 0) if d[0] == 'z' else (3, d[1], d[2], d[3], d[4]))
            if len(s) > 3: out.append((4, (s[3] - 0x20000) >> 4, s[4], 8 * s[5], 0))
        if end[0] == 'ret': out.append((8, 0, 0, 0, 0))
        elif end[0] == 'go': fix.append(len(out)); out.append((7, end[1], end[1], 0, 0))
        elif end[0] == 'if': out.append((4, 1, end[1], 0, 0)); fix.append(len(out)); out.append((5, end[2], end[3], 0, 0))
        else: fix.append(len(out)); out.append((6, end[2], end[3], G(end[1]), 0))
    for i in fix: x = out[i]; out[i] = (x[0], at[x[1]], at[x[2]]) + x[3:]
    return out

# What stands before the C: the types and names of docs/better-c.h that occur here, for C++, and pieces of vectors, which that has not.
HEAD = r'''
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <csetjmp>
#include <utility>
#include <type_traits>
#include <sys/mman.h>
typedef int8_t i8; typedef int16_t i16; typedef long long i64; typedef uint8_t byte; typedef uint8_t u8; typedef uint16_t u16; typedef unsigned uint; typedef unsigned long long u64;
typedef uint8_t raw8; typedef uint16_t raw16; typedef unsigned raw32; typedef unsigned long long raw64; typedef unsigned __int128 raw128; typedef i64 code(...);
template <class T, class F> static T same(F x) { T r; static_assert(sizeof r == sizeof x); memcpy(&r, &x, sizeof r); return r; }
static int asint(float x) { return same<int>(x); } static uint asuint(float x) { return same<uint>(x); } static i64 asint64(double x) { return same<i64>(x); } static u64 asuint64(double x) { return same<u64>(x); }
static float asfloat(uint x) { return same<float>(x); } static double asdouble(u64 x) { return same<double>(x); }
// A vector is made of numbers and of pieces of others, one behind the other; of one number alone it has all lanes. What a piece is counted as does not matter, only its bits.
template <int N> struct lanes { uint v[N]; operator uint() const { return v[0]; } operator int() const { return v[0]; } operator u16() const { return v[0]; } operator i16() const { return v[0]; } operator u8() const { return v[0]; } operator i8() const { return v[0]; } operator float() const { return same<float>(v[0]); } operator raw64() const { u64 r = 0; memcpy(&r, v, N < 2 ? 4 : 8); return r; } operator i64() const { return (raw64)*this; } operator char() const { return v[0]; } operator raw128() const { raw128 r = 0; memcpy(&r, v, 4 * N); return r; } };
// One lane alone calculates as a number.
#define LANE(op) template <class T> static auto operator op(lanes<1> a, T b) requires std::is_arithmetic_v<T> { return a.v[0] op b; } template <class T> static auto operator op(T a, lanes<1> b) requires std::is_arithmetic_v<T> { return a op b.v[0]; } static auto operator op(lanes<1> a, lanes<1> b) { return a.v[0] op b.v[0]; }
LANE(&) LANE(|) LANE(^) LANE(+) LANE(-) LANE(*) LANE(<<) LANE(>>) LANE(==) LANE(!=) LANE(<) LANE(>) LANE(<=) LANE(>=)
template <class T, int N> struct vec {
  T v[N];
  vec() {}
  template <class A> static constexpr bool number = std::is_arithmetic_v<A> && sizeof(A) <= 8;
  template <int COUNT, class A> static int put(char *to, int at, A a) { if constexpr (number<A> && COUNT > 1) { T t = a; memcpy(to + at, &t, sizeof t); return at + sizeof t; } else { if (at + sizeof a > sizeof(T) * N) __builtin_trap(); memcpy(to + at, &a, sizeof a); return at + sizeof a; } }
  vec(lanes<1> a) { T t; static_assert(sizeof t >= 4); memcpy(&t, a.v, 4); for (T &x : v) x = t; }
  template <class... A> vec(A... a) { if constexpr (sizeof...(A) == 1 && ((number<A> && (sizeof(A) < 8 || sizeof(T) == 8)) && ...)) for (T &x : v) ((x = a), ...); else { int at = 0; ((at = put<sizeof...(A)>((char *)v, at, a)), ...); if (at != sizeof v) __builtin_trap(); } }
  operator raw64() const requires(sizeof(T) * N == 8) { return same<raw64>(*this); } operator raw128() const requires(sizeof(T) * N == 16) { return same<raw128>(*this); }
};
template <int... I, class A> static lanes<sizeof...(I)> pick(A a) { uint x[4] = {}; memcpy(x, &a, sizeof a); return {{x[I]...}}; }
typedef vec<int, 2> ivec2; typedef vec<uint, 2> uvec2; typedef vec<float, 2> vec2; typedef vec<int, 4> ivec4; typedef vec<uint, 4> uvec4; typedef vec<float, 4> vec4; typedef vec<i64, 2> i64vec2; typedef vec<u64, 2> u64vec2; typedef vec<double, 2> dvec2;
#define undefined 0
template <class T> static u64 bits(T x) { u64 r = 0; memcpy(&r, &x, sizeof x < 8 ? sizeof x : 8); return r; }
template <class T> static raw128 all(T x) { raw128 r = 0; memcpy(&r, &x, sizeof x); return r; }
#define CONCAT(a, b, n, m) (bits(a) << 8 * (m) | bits(b) & (~0ull >> 64 - 8 * (m)))
#define CONCAT11(a, b) ((u16)CONCAT((u8)(a), b, 1, 1))
#define CONCAT12(a, b) ((uint)CONCAT((u8)(a), b, 1, 2))
#define CONCAT13(a, b) ((uint)CONCAT((u8)(a), b, 1, 3))
#define CONCAT21(a, b) ((uint)CONCAT((u16)(a), b, 2, 1))
#define CONCAT22(a, b) ((uint)CONCAT((u16)(a), b, 2, 2))
#define CONCAT31(a, b) ((uint)CONCAT((uint)(a), b, 3, 1))
#define CONCAT17(a, b) CONCAT((u8)(a), b, 1, 7)
#define CONCAT26(a, b) CONCAT((u16)(a), b, 2, 6)
#define CONCAT62(a, b) CONCAT((u64)(a), b, 6, 2)
#define CONCAT71(a, b) CONCAT((u64)(a), b, 7, 1)
#define CONCAT44(a, b) (bits(a) << 32 | (uint)bits(b))
#define SUB162(x, k) ((u16)(all(x) >> 8 * (k)))
#define SUB161(x, k) ((u8)(all(x) >> 8 * (k)))
#define SUB82(x, k) ((u16)(bits(x) >> 8 * (k)))
#define SUB81(x, k) ((u8)(bits(x) >> 8 * (k)))
#define SUB42(x, k) ((u16)(bits(x) >> 8 * (k)))
#define SUB41(x, k) ((u8)(bits(x) >> 8 * (k)))
#define PART(x, at, n) (*(BYTES_##n *)((char *)&(x) + (at)))
#define BYTES_1 u8
#define BYTES_2 u16
#define BYTES_4 uint
#define BYTES_8 u64
#define CONCAT88(a, b) ((raw128)bits(a) << 64 | bits(b))
#define SUB168(x, k) ((u64)(all(x) >> 8 * (k)))
#define SUB164(x, k) ((uint)(all(x) >> 8 * (k)))
#define SUB84(x, k) ((uint)(bits(x) >> 8 * (k)))
struct Event { uint what; u64 id, value, open; u8 out[64], free[64]; };
static const int MOST = 60; static Event seen[3][MOST]; static int count[3], now; static u64 seed; static u8 out[64], unput[64], fill; static jmp_buf done;
static u64 mix(u64 x) { x ^= x >> 31; x *= 0x7fb5d329728ea185ull; x ^= x >> 27; x *= 0x81dadef4bc2dd44dull; return x ^ x >> 33; }
static u64 note(uint what, u64 id, u64 value, u64 open = 0) {
  int n = count[now]; Event &e = seen[now][n]; e.what = what; e.id = id; e.value = value; e.open = open; memcpy(e.out, out, 64); memcpy(e.free, unput, 64);
  if (++count[now] == MOST || what > 8) longjmp(done, 1);
  u64 x = mix(seed * 1000003 + n * 7919 + 17);
  if (x % 5 == 0) { u64 y = mix(x); memcpy(out + 4 * (x / 5 % 15), &y, 8); memset(unput + 4 * (x / 5 % 15), 0, 8); }      // Whoever is called may change what a1 points to.
  return mix(x + 1);
}
static raw32 FUN_140020010(uint i) { u64 x = note(1, i, 0); return x % 5 < 2 ? 0 : x % 5 == 2 ? 1 : x >> 32; }
// What these two leave in rax nobody uses, but the C may give it back.
static raw64 FUN_140020000(uint i, uint v) { note(0, i, v); return 0; }
static raw64 FUN_140020020(uint i, u64 v) { note(2, i, v); return 0; }
static raw64 FUN_140020030(uint i) { u64 x = note(3, i, 0); return x % 4 == 0 ? 0 : x % 8 == 1 ? x >> 34 : mix(x); }
// Whoever is called leaves in the registers that it may use whatever it likes: `fill`.
static u8 dirt[16] __attribute__((aligned(16)));
static void spoil() { asm volatile("movaps %0, %%xmm0\n movaps %%xmm0, %%xmm1\n movaps %%xmm0, %%xmm2\n movaps %%xmm0, %%xmm3\n movaps %%xmm0, %%xmm4\n movaps %%xmm0, %%xmm5" : : "m"(dirt) : "xmm0", "xmm1", "xmm2", "xmm3", "xmm4", "xmm5"); }
__attribute__((ms_abi)) static u64 m0(uint i, uint v) { FUN_140020000(i, v); spoil(); return same<u64>(*(u64 *)dirt); }
__attribute__((ms_abi)) static u64 m1(uint i) { u64 x = FUN_140020010(i); spoil(); return x | *(u64 *)dirt << 32; }
__attribute__((ms_abi)) static u64 m2(uint i, u64 v) { FUN_140020020(i, v); spoil(); return *(u64 *)dirt; }
__attribute__((ms_abi)) static u64 m3(uint i) { u64 x = FUN_140020030(i); spoil(); return x; }
static u8 *page; static u8 stack[1 << 17] __attribute__((aligned(64)));
static void begin(int k) { now = k; count[k] = 0; memset(unput, 0, 64); for (int i = 0; i < 8; i++) { u64 x = mix(seed * 31 + i); memcpy(out + 8 * i, &x, 8); } }
static void machine() {
  begin(0); memset(dirt, fill, 16); memset(stack + sizeof stack - 0x1000, fill, 0x1000); u64 top = (u64)(stack + sizeof stack - 0x40), to = (u64)page + 0x1000, a = (u64)out, b = mix(seed + 5), c = mix(seed + 6);
  if (setjmp(done)) return;
  register u64 third asm("r8") = c;
  asm volatile("movaps %[dirt], %%xmm0\n movaps %%xmm0, %%xmm1\n movaps %%xmm0, %%xmm6\n movq %%rsp, %%r12\n movq %[top], %%rsp\n callq *%%rax\n movq %%r12, %%rsp" : "+c"(a), "+d"(b), "+r"(third), "+a"(to) : [top] "r"(top), [dirt] "m"(dirt)
               : "r12", "rbx", "rsi", "rdi", "r9", "r10", "r11", "memory", "cc", "xmm0", "xmm1", "xmm2", "xmm3", "xmm4", "xmm5", "xmm6");
  note(9, 0, 0);
}
// The model: what every byte is, and whether it is nobody's.
struct Do { short what; int a, b, c, d; };
static void model(const Do *l) {
  static u8 v[640], u[640]; begin(1); memset(v, fill, sizeof v); memset(u, 1, sizeof u); u64 b = mix(seed + 5), c = mix(seed + 6);
  auto put = [](int at, const void *p, int n) { memcpy(v + at, p, n); memset(u + at, 0, n); }; put(24, &b, 8); put(40, &b, 8); put(56, &c, 8);
  if (setjmp(done)) return;
  auto open = [](int at, int n) { u64 r = 0; for (int i = 0; i < n; i++) if (u[at + i]) r |= 0xffull << 8 * i; return r; }; auto word = [](int at, int n) { u64 r = 0; memcpy(&r, v + at, n); return r; };
  memcpy(v + 512, out, 64); memset(u + 512, 0, 64);
  for (int i = 0;;) {
    const Do &s = l[i++];
    if (s.what == 1) { memmove(v + s.a, v + s.b, s.c); memmove(u + s.a, u + s.b, s.c); }
    else if (s.what == 2) { memset(v + s.a, 0, s.c); memset(u + s.a, 0, s.c); }
    // The zeros above something of which every byte is nobody's are nobody's too: no compiler makes them for their own sake.
    else if (s.what == 3) { bool none = true; for (int k = 0; k < s.c; k++) none &= u[s.b + k]; u8 t[16], w[16]; memcpy(t, v + s.b, s.c); memcpy(w, u + s.b, s.c); memcpy(v + s.a, t, s.c); memcpy(u + s.a, w, s.c); memset(v + s.a + s.c, 0, s.d - s.c); memset(u + s.a + s.c, none, s.d - s.c); }
    else if (s.what == 4) {
      memcpy(out, v + 512, 64); memcpy(unput, u + 512, 64); u64 x = 0; int n = s.a == 3 ? 8 : s.a == 1 ? 4 : 0;
      if (s.a == 0) note(0, s.b, word(s.c, 4), open(s.c, 4)); else if (s.a == 2) note(2, s.b, word(s.c, 8), open(s.c, 8)); else if (s.a == 1) x = FUN_140020010(s.b); else x = FUN_140020030(s.b);
      memcpy(v + 512, out, 64); memcpy(u + 512, unput, 64); memset(v, fill, 24); memset(u, 1, 24); memset(v + 128, fill, 96); memset(u + 128, 1, 96); if (n) put(0, &x, n);
    } else if (s.what == 5) i = word(0, 4) ? s.b : s.a;
    else if (s.what == 6) { if (open(s.c, 8)) note(10, 0, 0); i = word(s.c, 8) ? s.b : s.a; }
    else if (s.what == 7) i = s.a;
    else { memcpy(out, v + 512, 64); memcpy(unput, u + 512, 64); note(9, 0, 0); }
  }
}
template <class R, class... A, size_t... I> static void go(R (*f)(A...), std::index_sequence<I...>) { u64 a[4] = {(u64)out, mix(seed + 5), mix(seed + 6), 0}; f((A)a[I]...); }
template <class R, class... A> static void run(R (*f)(A...)) { begin(2); if (setjmp(done)) return; go(f, std::index_sequence_for<A...>{}); note(9, 0, 0); }
static const char *NAMES[] = {"call4", "ask", "call8", "new8", "", "", "", "", "", "end", "stop"};
template <class F> static void check(int number, F *f, const char *code, int bytes, const Do *l, int runs) {
  memset(page + 0x1000, 0xcc, 0x4000); memcpy(page + 0x1000, code, bytes); long unset = 0, all = 0;
  for (int s = 1; s <= runs; s++) {
    seed = s + number * 100ull; fill = s % 3 == 0 ? 0 : mix(seed) | 1; machine(); model(l); run(f);
    for (int who = 0; who < 3; who += 2) for (int i = 0; i < count[1]; i++) {
      Event &a = seen[1][i], &d = seen[who][i]; const char *name = who ? "the C" : "THE MACHINE, so the model is wrong";
      if (a.what == 10) break;                                                                       // It goes on with what nobody has put there.
      if (i >= count[who] || a.what != d.what || a.id != d.id) { printf("BAD %d run %d event %d: %s(%llu), but %s: %s(%llu)\n", number, s, i, NAMES[a.what], a.id, name, i < count[who] ? NAMES[d.what] : "nothing", i < count[who] ? d.id : 0); return; }
      if (who) all++, unset += a.open != 0;
      if ((a.value ^ d.value) & ~a.open) { printf("BAD %d run %d event %d: %llu gets %llx, from %s %llx (nobody's: %llx)\n", number, s, i, a.id, a.value, name, d.value, a.open); return; }
      for (int k = 0; k < 64; k++) if (a.out[k] != d.out[k] && !a.free[k]) { printf("BAD %d run %d event %d (%s %llu): byte %d behind a1 is %x, from %s %x\n", number, s, i, NAMES[a.what], a.id, k, a.out[k], name, d.out[k]); return; }
    }
  }
  printf("ok %ld %ld\n", all, unset);
}
static void start() {
  page = (u8 *)mmap((void *)0x140000000, 0x21000, PROT_READ | PROT_WRITE | PROT_EXEC, MAP_PRIVATE | MAP_ANONYMOUS | MAP_FIXED, -1, 0); void *to[4] = {(void *)m0, (void *)m1, (void *)m2, (void *)m3};
  for (int i = 0; i < 4; i++) { u8 *p = page + 0x20000 + 16 * i; p[0] = 0x48; p[1] = 0xb8; memcpy(p + 2, &to[i], 8); p[10] = 0xff; p[11] = 0xe0; }
}
'''
def spelled(text):
    """`x.zw` is no C++: pick<2, 3>(x). And no jump may go past `int x = 1;` there: declared in front."""
    names = {}
    def split(m): names[m[3]] = m[2]; return m[1] + m[3].lstrip('*') + ' = '
    head, body = text.split('\n', 1); body = re.sub(r'(?m)^( +)(?!return|goto|else|case)(\w+) (\*?\w+) = ', split, body)
    text = head + '\n' + ''.join(f'  {t} {x};\n' for x, t in names.items()) + body
    while True:
        m = re.search(r'\.([xyzw]{1,4})\b', text)
        if not m: return text
        i = m.start(); depth = 0
        if text[i - 1] in ')]':
            while True:
                i -= 1; depth += (text[i] in ')]') - (text[i] in '([')
                if depth == 0: break
        while i and re.match(r'\w', text[i - 1]): i -= 1
        text = text[:i] + 'pick<' + ', '.join(str('xyzw'.index(c)) for c in m[1]) + '>(' + text[i:m.start()] + ')' + text[m.end():]
def tried(made, code):
    """The C of each, what is different, where the engine stopped, why it refused, how many are right, and what was compared."""
    tmp = os.environ.get('TMP', '/tmp'); prog = os.environ.get('PROG', tmp + '/anew'); runs = int(os.environ.get('RUNS', 8)); out = []; stops = {}
    while len(out) < len(code):
        p = subprocess.run([prog, '-', '-', '-', 'graphs'], input='\n'.join(x.hex() + ';halves' for x in code[len(out):]) + '\n', capture_output=True, text=True, timeout=20 + len(code) / 50); out += re.split(r'(?m)^@', p.stdout)[1:]
        if len(out) < len(code): stops[len(out)] = 'STOPPED: ' + p.stderr.strip().split('\n')[0][:150]; out.append('stopped\n')
    why = {}; text = {}; bad = []; calls = open_ = right = 0
    for i, x in enumerate(out):
        head, x = x.split('\n', 1)
        if head == 'stopped': continue
        if head: why[head] = why.get(head, 0) + 1
        else: text[i] = x
    with tempfile.TemporaryDirectory(dir=tmp) as d:
        for some in [sorted(text)[i:i + 500] for i in range(0, len(text), 500)]:
            for _ in range(6):
                lines = HEAD.split('\n'); whose = {}
                for i in some:
                    first = len(lines) + 1; lines += (f'namespace f{i} {{\n' + spelled(text[i]).rstrip() + '\n}').split('\n')
                    for l in range(first, len(lines) + 1): whose[l] = i
                lines += [f'static const Do M{i}[] = {{' + ', '.join('{%d, %d, %d, %d, %d}' % x for x in modelled(made[i])) + '};' for i in some]; lines += ['int main() { setvbuf(stdout, 0, _IOLBF, 0); start();'] + [f'check({i}, f{i}::FUN_140001000, "{"".join(chr(92) + "x%02x" % c for c in code[i])}", {len(code[i])}, M{i}, {runs});' for i in some] + ['}']
                open(d + '/x.cpp', 'w').write('\n'.join(lines)); p = subprocess.run(['g++', '-std=gnu++20', '-O0', '-w', '-fpermissive', '-fwrapv', '-fno-strict-aliasing', '-fmax-errors=0', d + '/x.cpp', '-o', d + '/x'], capture_output=True, text=True)
                if p.returncode == 0: break
                wrong = {}
                for l, e in re.findall(r'x\.cpp:(\d+):\d+: error: (.*)', p.stderr):
                    if int(l) in whose: wrong.setdefault(whose[int(l)], f'{e}: {lines[int(l) - 1].strip()}')
                if not wrong: raise Exception('g++ says ' + p.stderr[-600:])
                bad += [(len(made[i]), 'no C: ' + e, i) for i, e in wrong.items()]; some = [i for i in some if i not in wrong]
            p = subprocess.run([d + '/x'], capture_output=True, text=True, timeout=300); done = [l for l in p.stdout.split('\n') if l]
            for l in done:
                if l.startswith('ok '): right += 1; calls += int(l.split()[1]); open_ += int(l.split()[2])
                else: _, i, e = l.split(' ', 2); bad.append((len(made[int(i)]), e, int(i)))
            if p.returncode: i = some[min(len(done), len(some) - 1)]; raise Exception(f'the program ends with {p.returncode} in\n{text[i]}\n{made[i]}')
    return text, bad, stops, why, right, calls, open_
def smaller(r, blocks, kind):
    """The same mistake with as little as possible around it."""
    def fewer(l):
        for i, (steps, end) in enumerate(l):
            for j in range(len(steps)):
                if end[0] != 'test' or j < len(steps) - 1: yield l[:i] + [(steps[:j] + steps[j + 1:], end)] + l[i + 1:]
            if end[0] in ('if', 'test'):
                for to in end[2:]:
                    if to > i: yield l[:i] + [(steps, ('go', to))] + l[i + 1:]
            if end[0] not in ('ret',): yield l[:i] + [(steps, ('ret',))] + l[i + 1:]
        for i in range(1, len(l)):                                                                    # Without block i: whoever goes there goes on behind it.
            to = l[i][1][1] if l[i][1][0] == 'go' else None; used = any(i in e[1:] if e[0] == 'go' else i in e[2:] for s, e in l if e[0] != 'ret')
            if to == i or used and to is None: continue
            new = lambda x: (to if x == i else x) - ((to if x == i else x) > i)
            yield [(s, e if e[0] == 'ret' else ('go', new(e[1])) if e[0] == 'go' else e[:2] + tuple(new(x) for x in e[2:])) for j, (s, e) in enumerate(l) if j != i]
    while True:
        l = list(fewer(blocks)); code = [assemble(random.Random(3), x) for x in l]
        if not l: return blocks
        _, bad, stops, *_ = tried(l, code); found = [i for _, e, i in bad if kind_of(e) == kind] + [i for i, e in stops.items() if kind_of(e) == kind]
        if not found: return blocks
        blocks = l[min(found, key=lambda i: len(code[i]))]
kind_of = lambda e: re.sub(r'\b[0-9a-f]+\b|\(.*?\)|[0-9]+', '', e.split(': ', 1)[0] if e.startswith('no C') else e.split(' behind a1')[0].split(' gets ')[0])[-12:]
def written(blocks): return '\n'.join(f'  // {i}: {z}' for i, z in enumerate(([s[0] for s in q[0]], q[1]) for q in blocks))
def part(k, count, seed, most):
    r = random.Random(seed * 1000 + k); made = [make(r, most) for _ in range(count)]; code = [assemble(r, x) for x in made]
    try: text, bad, stops, why, right, calls, open_ = tried(made, code)
    except Exception as e: print(f'part {k}: {e}'); return 1
    for i, x in stops.items(): why[x] = why.get(x, 0) + 1; print('STOP', code[i].hex())
    bad.sort(key=lambda y: (y[0], len(text[y[2]]))); print('part', k, count, len(bad), sum(why.values()), sum(len(x) for x in made), right, calls, open_)
    if os.environ.get('OUT'):
        for y in bad: open(f'{os.environ["OUT"]}/{seed}.{k}.{y[2]}', 'w').write(f'{y[0]} blocks: {y[1]}\n' + text[y[2]] + '// ' + code[y[2]].hex() + '\n')
    for y in bad[:int(os.environ.get('SHOW_', 3))]:
        l, c, t, e = made[y[2]], code[y[2]], text[y[2]], y[1]
        if os.environ.get('SMALL'):
            l = smaller(r, l, kind_of(e)); c = assemble(random.Random(3), l); t, b, *_ = tried([l] * 9, [c] * 9); t = t.get(0, ''); e = b[0][1] if b else e
        print(f'BAD {len(l)} blocks: {e}\n' + written(l) + '\n' + t + '  // ' + c.hex())
    for y, z in why.items(): print('why', z, y)
    return 0
def main():
    a = [int(x) for x in sys.argv[1:]] + [2000, 1, 12, 3][len(sys.argv) - 1:]
    if os.environ.get('PART'): sys.exit(part(int(os.environ['PART']) - 1, *a[:3]))
    ps = [subprocess.Popen([sys.executable, __file__] + [str(a[0] // 4)] + sys.argv[2:], env=dict(os.environ, PART=str(k + 1), SHOW_=str(a[3])), stdout=subprocess.PIPE, text=True) for k in range(4)]
    sums = [0] * 7; ok = 0; bad = []; whys = {}; stops = []
    for p in ps:
        for l in re.split(r'(?m)^(?=BAD |why |part |STOP )', p.communicate()[0]):
            if l.startswith('part ') and ':' not in l.split('\n')[0]: ok += 1; sums = [x + int(y) for x, y in zip(sums, l.split()[2:9])]
            elif l.startswith('part '): print(l.strip())
            elif l.startswith('why '): w = l.strip().split(' ', 2); whys[w[2]] = whys.get(w[2], 0) + int(w[1])
            elif l.startswith('STOP '): stops.append(l.strip())
            elif l.startswith('BAD '): bad.append((int(l.split()[1]), len(l), l))
    stops.sort(key=len); print(''.join(x + '\n' for x in stops[:a[3]]), end=''); bad.sort(); print(''.join(l for _, _, l in bad[:a[3]]), end='')
    n, d, no, blocks, right, calls, unset = sums; print(f'parts {ok} of 4, functions {n}, blocks {blocks}, different {d}, stopped {len(stops)}, refused {no}' + (f' ({"; ".join(f"{y} {x}" for x, y in whys.items())})' if whys else '') + f', right {right}, calls compared {calls}, with something in them that nobody had put there {unset}')
    sys.exit(ok < 4 or d > 0 or right == 0 or len(stops) > 0)
main()
