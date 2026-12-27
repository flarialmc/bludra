#!/usr/bin/env python3
"""graphs.py [COUNT=2000] [SEED=1] [BLOCKS=40] [SHOW=3]: does the C go where the machine code goes, whatever way that goes? Makes functions of machine code from random
flow graphs: loops in loops and beside each other, circles with several ways in, switches, ends that stand twice, blocks that do nothing, three variables that are set and asked
about anywhere, one of them on the stack in half of the functions. A third have a cookie of the stack whose failing check goes on in some block that others reach too:
that way is taken out after the blocks were put in order. $TMP/anew makes C of them. Then both are run, the graph and the C, with the same answers to every question: they have to call the same functions with the same
numbers in the same order, and give back the same. In a third of them two floating numbers are compared, of which one may be no number (NaN). Four parts side by side. Prints totals, and the smallest that are different. Exit status 1 if there is one, or if a function
took over LIMIT seconds (10). OUT=FILE keeps the smallest. PROG=FILE is another program than $TMP/anew. STYLE=1 prints what the C is like: gotos and levels.
ONLY=PART:NUMBER, as the line BAD says it, with the same COUNT, SEED and BLOCKS: that function alone."""
import os, random, re, struct, subprocess, sys
REGS = ['esi', 'edi', 'ebx']; NUM = {'eax': 0, 'ecx': 1, 'edx': 2, 'ebx': 3, 'esi': 6, 'edi': 7}
F, G, CELLS, COOKIE = 0x20000, 0x20010, 0x20800, 0x20900
SIGNED = lambda x: (x & 0xffffffff ^ 0x80000000) - 0x80000000
HOWS = {'e': (4, lambda a, b: a == b), 'b': (2, lambda a, b: a < b), 'be': (6, lambda a, b: a <= b), 'l': (12, lambda a, b: SIGNED(a) < SIGNED(b)), 'le': (14, lambda a, b: SIGNED(a) <= SIGNED(b))}

# ---- A random function: blocks of (steps, end). Steps: ('call', id, reg), ('set', reg, number), ('move', reg, reg), ('add', reg, n), n a byte with a sign, ('ask', reg, id),
# ('load', reg, k): cell k of the memory, which may be another after every call. ('peek', reg, at): the cell whose number is in register `at`.
# ('read', reg) and ('step',): the cell that a pointer of 8 bytes in rbp stands on, and to the next one. It begins at cell 0.
# Ends: ('if', what, on, to), ('go', to), ('ret', reg or number), ('switch', id, [ways], default or None). `what`: ('ask', id), (reg, number) or (reg, number, how), with
# `how` one of HOWS; plain is equal; ('real', reg, place, reg, how, turn): both as floating numbers, the second the register itself or, with `place` 1, the cell whose number is in it; ('both' or 'either', one of those, another), where the machine works out both before it asks.
# What the jumps behind `ucomiss a,b` ask for. 'ne' and 'eq' are two jumps, as compilers write `a != b` and `a == b`.
REALS = {'p': (10, lambda a, b: a != a or b != b), 'np': (11, lambda a, b: a == a and b == b), 'a': (7, lambda a, b: a > b), 'be': (6, lambda a, b: not a > b), 'ae': (3, lambda a, b: a >= b), 'b': (2, lambda a, b: not a >= b),
         'e': (4, lambda a, b: not (a < b or a > b)), 'ne': (0, lambda a, b: a != b), 'eq': (0, lambda a, b: a == b)}
real = lambda x: struct.unpack('<f', struct.pack('<I', x & 0xffffffff))[0]
def make(r, most):
    n = r.randint(3, r.choice([6, 10, 18, most])); far = r.choice([2, 3, 5, 9]); back = r.choice([0, 0.05, 0.1, 0.2]); ids = iter(range(1, 10**6)); blocks = []
    many = r.choice([0, 0.05, 0.15]); busy = r.choice([0.2, 0.5, 0.9]); ends = r.choice([0.03, 0.1, 0.25])
    def way(i):
        if r.random() < back: return r.randrange(0, n)
        return min(n - 1, i + 1 + r.randrange(far))
    for i in range(n):
        steps = []
        while r.random() < busy and len(steps) < 4:
            k = r.random()
            if k < 0.45: steps.append(('call', next(ids), r.choice(REGS)))
            elif k < 0.7: steps.append(('set', r.choice(REGS), r.randrange(4)))
            elif k < 0.8: steps.append(('move', r.choice(REGS), r.choice(REGS)))
            elif k < 0.86: steps.append(('add', r.choice(REGS), 1))
            elif k < 0.91: steps.append(('load', r.choice(REGS), r.randrange(4)))
            elif k < 0.95: steps.append(('peek', r.choice(REGS), r.choice(REGS)))
            else: steps.append(('ask', r.choice(REGS), next(ids)))
        k = r.random()
        if i == n - 1 or k < ends: end = ('ret', r.choice(REGS + [0, 1, 7]))
        elif k < ends + many: end = ('switch', next(ids), [way(i) for _ in range(r.randint(3, 7))], way(i))
        elif k < 0.8: end = ('if', ('ask', next(ids)) if r.random() < 0.6 else (r.choice(REGS), r.randrange(3)), way(i), way(i))
        else: end = ('go', way(i))
        # As compilers do: a value that was just worked out is asked about.
        if end[0] == 'if' and steps and steps[-1][0] == 'ask' and r.random() < 0.7: end = ('if', (steps[-1][1], r.randrange(2)), end[2], end[3])
        if end[0] == 'if' and r.random() < 0.08: end = ('if', (r.choice(['both', 'either']),) + tuple((r.choice(REGS), r.randrange(3), r.choice(['e', 'b', 'be', 'l'])) for _ in '12'), end[2], end[3])
        blocks.append((steps, end))
    # Conditions behind each other that lead to one place, and values that are set for one of them and asked about again.
    if n > 6 and r.random() < 0.5:
        i = r.randrange(0, n - 5); m = r.randint(2, 4); out = min(n - 1, i + m + r.randrange(3)); reg = r.choice(REGS); some = lambda: (r.choice([reg, reg, *REGS]), r.randrange(3), r.choice(['e', 'e', 'b', 'be', 'l']))
        for k in range(m):
            ways = [i + k + 1, out]; r.random() < 0.5 and ways.reverse()
            blocks[i + k] = ([r.choice([('load', reg, r.randrange(4)), ('load', reg, r.randrange(4)), ('ask', reg, next(ids)), ('add', reg, 1)])] if r.random() < 0.6 else [], ('if', (r.choice(['both', 'either']), some(), some()) if r.random() < 0.4 else some()) + tuple(ways))
    # One of two values, where the way to one of them comes through a question that sets something for it.
    if n > 7 and r.random() < 0.3:
        i = r.randrange(0, n - 6); x, y, z = r.sample(REGS, 3); some = lambda q: (q, r.randrange(3), r.choice(['e', 'b', 'be', 'l'])); turn = lambda *w: w if r.random() < 0.5 else w[::-1]
        blocks[i] = (blocks[i][0], ('if', some(y)) + turn(i + 1, i + 2)); blocks[i + 1] = ([('load', y, r.randrange(4))] + ([r.choice([('load', z, r.randrange(4)), ('set', z, 1)])] if r.random() < 0.5 else []), ('if', some(y)) + turn(i + 2, i + 3))
        blocks[i + 2] = ([('move', x, y)] + ([('add', x, 1)] if r.random() < 0.5 else []), ('go', i + 4)); blocks[i + 3] = ([('set', x, r.randrange(3))], ('go', i + 4)); blocks[i + 4] = ([('call', next(ids), x)] + blocks[i + 4][0], blocks[i + 4][1])
    # A loop that counts, with one inside from whose middle it goes on.
    if n > 8 and r.random() < 0.25:
        i = r.randrange(0, n - 7); x, y, z = r.sample(REGS, 3); most = (x, r.randrange(2, 7), r.choice(['l', 'b', 'le', 'be'])); step = i + 4; out = i + 5
        blocks[i] = (blocks[i][0] + [('set', x, r.randrange(3))], ('if', most, out, i + 1)); blocks[i + 1] = ([('ask', y, next(ids))], ('go', i + 2))
        blocks[i + 2] = ([('ask', z, next(ids)), ('call', next(ids), x)], ('if', (z, r.randrange(3), r.choice(['e', 'b'])), i + 3, r.choice([step, step, out])))
        blocks[i + 3] = ([('add', y, 1)], ('if', (y, r.randrange(3, 9), r.choice(['b', 'be', 'e'])), step, i + 2)); blocks[step] = ([('add', x, 1)], ('if', most, out, i + 1))
    # A walk over the cells: what is read through a register that is moved in the same round, before it, between or behind, and asked about up to three times.
    if n > 8 and r.random() < 0.3:
        i = r.randrange(0, n - 7); at, x, y = r.sample(REGS, 3); some = lambda q: (q, r.randrange(4), r.choice(['e', 'e', 'b', 'be'])); m = r.randint(2, 4); out = [i + m, min(n - 1, i + m + 1)]; peek = r.randrange(m); move = r.randrange(m)
        for k in range(m):
            steps = ([('peek', x, at)] if k == peek else []) + ([('add', at, 1)] if k == move else []) + ([('call', next(ids), at)] if r.random() < 0.15 else []) + ([('peek', y, at)] if r.random() < 0.3 else [])
            if r.random() < 0.3: steps = steps[::-1]
            ask = ('if', (r.choice(['both', 'either']), some(x), some(r.choice([x, y]))) if r.random() < 0.3 else some(r.choice([x, x, y])))
            ways = [i + k + 1 if k < m - 1 else i, r.choice(out)]; r.random() < 0.5 and ways.reverse()
            blocks[i + k] = (steps, ask + tuple(ways))
    # The same as text loops have it: a question in front of the read, the count, both moved together, and the value asked about again behind that.
    if n > 9 and r.random() < 0.25:
        i = r.randrange(0, n - 7); at, x, y = r.sample(REGS, 3); some = lambda q: (q, r.randrange(4), r.choice(['e', 'e', 'b', 'be'])); out = [i + 4, i + 5]; turn = lambda t, o: (t, o) if r.random() < 0.5 else (o, t)
        moves = [('add', at, 1), ('add', y, r.choice([1, 0xff]))]; r.random() < 0.5 and moves.reverse(); early = r.random() < 0.3
        blocks[i] = (blocks[i][0], ('go', i + 1)); blocks[i + 1] = ([], ('if', some(r.choice([at, y]))) + turn(i + 2, out[0]))
        blocks[i + 2] = ([('peek', x, at)] + (moves if early else []), ('if', some(x)) + turn(i + 3, out[0]))
        k = i + 3; last = r.choice([('both', some(x), some(x)), ('either', some(x), some(x)), some(x)])
        if r.random() < 0.7: blocks[k] = ([], ('if', some(y)) + turn(k + 1, out[1])); k += 1; out = [i + 5, i + 6]
        blocks[k] = ([] if early else moves, ('if', last) + turn(i + 1, out[1]))
    # That with a pointer: strncmp of a C library is such a loop, and has what was read once more behind the step.
    if n > 9 and r.random() < 0.3:
        i = r.randrange(0, n - 7); x, y = r.sample(REGS, 2); some = lambda q: (q, r.randrange(4), r.choice(['e', 'e', 'b', 'be'])); out = [i + 5, i + 6]; turn = lambda t, o: (t, o) if r.random() < 0.6 else (o, t)
        steps = [[], [('read', x)], [], []]; at = r.randrange(4); steps[at] = steps[at] + [('step',)] if r.random() < 0.6 else [('step',)] + steps[at]
        steps[r.randrange(4)].append(('add', y, r.choice([1, 0xff])))
        if r.random() < 0.3: steps[r.randrange(1, 4)].append(r.choice([('call', next(ids), x), ('read', y), ('set', y, 1)]))
        blocks[i] = (blocks[i][0], ('go', i + 1))
        for k in range(4): blocks[i + 1 + k] = (steps[k], ('if', some(y) if k in (0, 2) else some(x) if k == 1 or r.random() < 0.3 else (r.choice(['both', 'either']), some(x), some(x))) + turn(i + 2 + k if k < 3 else i + 1, r.choice(out)))
    # Trees of comparisons of one value, as compilers make them of a switch.
    # Often something was added to it just before, so that a range can go over 0; and there can be several, one in the arm of another.
    for _ in range(r.choice([0, 1, 1, 2, 3]) if n > 8 else 0):
        i = r.randrange(1, n - 6); m = r.randint(3, min(9, n - i - 1)); reg = r.choice(REGS); step = r.choice([1, 1, 2, 30]); more = r.choice([0, 0, 1, 2, 3, 5, 0x7f, 0x80, 0xfb, 0xfe, 0xff]); step = 1 if more else step; base = max(0, r.choice([0, 1, 4, more, more + 1]) if more < 9 else r.choice([0, 1, 4])); few = [min(n - 1, i + m + r.randrange(6)) for _ in range(r.randint(2, 5))]
        for k in range(m):
            next_ = i + k + 1 if k + 1 < m else r.choice(few); ways = [next_, r.choice(few) if r.random() < 0.7 or k + 2 >= m else i + r.randint(k + 1, m - 1)]; r.random() < 0.3 and ways.reverse()
            blocks[i + k] = (blocks[i + k][0] + [('ask', reg, next(ids))] if k == 0 and r.random() < 0.7 else blocks[i + k][0] if k == 0 else [], ('if', (reg, base + step * r.randrange(m + 1), r.choice(['e', 'e', 'e', 'b', 'be', 'l', 'le'])), ways[0], ways[1]))
        if more: blocks[i] = (blocks[i][0] + [('add', reg, more)], blocks[i][1])
    # Loops as compilers turn them round: the same question in front of the first round and at the end of each.
    if n > 6 and r.random() < 0.5:
        for _ in range(r.randint(1, 3)):
            i = r.randrange(0, n - 5); m = r.randint(1, 3); out = r.choice([i + m + 1, i + m + 1, min(n - 1, i + m + 2)]); reg = r.choice(REGS); ask = (reg, r.randrange(1, 9), r.choice(['e', 'b', 'be', 'l', 'le'])); turn = r.random() < 0.5
            ways = lambda t: (out, t) if turn else (t, out)
            blocks[i] = (blocks[i][0] + ([('ask', reg, next(ids))] if r.random() < 0.7 else []), ('if', ask) + ways(i + 1))
            blocks[i + m] = (blocks[i + m][0] + [r.choice([('add', reg, 1), ('add', reg, 1), ('ask', reg, next(ids)), ('move', reg, r.choice(REGS))])], ('if', ask) + ways(i + 1))
            # First values are given between the question and the first round.
            if m > 1 and r.random() < 0.5: blocks[i + 1] = ([r.choice([('set', x, r.randrange(4)), ('move', x, r.choice(REGS))]) for x in REGS if x != reg and r.random() < 0.7], ('go', i + 2)); blocks[i + m] = (blocks[i + m][0], ('if', ask) + ways(i + 2))
    # Ends that stand twice: some block ends as another one does, and goes where that goes.
    for _ in range(r.choice([0, 0, 1, 3])):
        a, b = r.randrange(n), r.randrange(n); s, end = blocks[a]
        if a != b and blocks[b][1][0] != 'ret': blocks[b] = (blocks[b][0] + s[-r.randint(0, 2):] if s else blocks[b][0], end)
    # Two floating numbers, one of which may be none, and what stands for the second was read or asked for just in front of it and is needed behind it too.
    if n > 5 and r.random() < 0.35:
        i = r.randrange(0, n - 4); x, y, z = r.sample(REGS, 3); place = r.randrange(2); out = r.choice([i + 3, min(n - 1, i + 4)]); turn = lambda t, o: (t, o) if r.random() < 0.5 else (o, t)
        blocks[i] = (blocks[i][0] + [('ask', x, next(ids))], ('if', (z, r.randrange(3), r.choice(['e', 'b', 'l']))) + turn(i + 1, out))
        blocks[i + 1] = ([('load', y, r.randrange(4)) if place or r.random() < 0.3 else ('ask', y, next(ids))], ('if', ('real', x, place, y, r.choice(list(REALS)), r.randrange(2))) + turn(i + 2, out))
        if r.random() < 0.7: blocks[i + 2] = (blocks[i + 2][0] + [('call', next(ids), y)], blocks[i + 2][1])
        if r.random() < 0.3: blocks[i + 3] = ([('call', next(ids), y)] + blocks[i + 3][0], blocks[i + 3][1])
    return blocks

def assemble(r, blocks):
    n = len(blocks); order = list(range(1, n)); r.random() < 0.4 and r.shuffle(order); order = [0] + order
    code = bytearray(); at = {}; fix = []; tables = []
    def b(*x): code.extend(x)
    def call(to): b(0xe8); fix.append((len(code), None, 0x1000, to)); code.extend(b'\0\0\0\0')
    def jump(op, to):
        code.extend(op); fix.append((len(code), to, 0, 0)); code.extend(b'\0\0\0\0')
    home = r.choice(REGS + [None] * 3)                                                       # This one lives at [rsp+0x28] and not in its register.
    def get(to, reg): b(0x8b, 0x44 | NUM[to] << 3, 0x24, 0x28) if reg == home else b(0x89, 0xc0 | NUM[reg] << 3 | NUM[to])
    def put(reg, of): b(0x89, 0x44 | NUM[of] << 3, 0x24, 0x28) if reg == home else b(0x89, 0xc0 | NUM[of] << 3 | NUM[reg])
    walks = any(x[0] in ('read', 'step') for y in blocks for x in y[0]); walks and b(0x55)
    b(0x53, 0x56, 0x57, 0x48, 0x83, 0xec, 0x30); put('esi', 'ecx'); put('edi', 'edx'); put('ebx', 'ecx')                          # push rbx, rsi, rdi; sub rsp,0x30
    def cell(at, *op): b(*op); fix.append((len(code), None, 0x1000, at)); code.extend(b'\0\0\0\0')
    guard = r.random() < 0.3
    if walks: b(0x48, 0x8d, 0x2d); fix.append((len(code), None, 0x1000, CELLS)); code.extend(b'\0\0\0\0')                             # lea rbp,[cells]
    if guard: cell(COOKIE, 0x48, 0x8b, 5); b(0x48, 0x31, 0xe0, 0x48, 0x89, 0x44, 0x24, 0x20)                                      # mov rax,[cookie]; xor rax,rsp; mov [rsp+0x20],rax
    number = lambda reg, v: (b(0xc7, 0x44, 0x24, 0x28), code.extend(struct.pack('<I', v))) if reg == home else (b(0x31, 0xc0 | NUM[reg] * 9) if v == 0 and r.random() < 0.5 else (b(0xb8 + NUM[reg]), code.extend(struct.pack('<I', v))))
    def ask(i): number('ecx', i); call(G)
    for pos, i in enumerate(order):
        at[i] = len(code); steps, end = blocks[i]; after = order[pos + 1] if pos + 1 < n else None
        for s in steps:
            if s[0] == 'call': number('ecx', s[1]); get('edx', s[2]); call(F)
            elif s[0] == 'set': number(s[1], s[2])
            elif s[0] == 'move' and home in s[1:]: get('eax', s[2]); put(s[1], 'eax')
            elif s[0] == 'move': b(0x89, 0xc0 | NUM[s[2]] << 3 | NUM[s[1]])
            elif s[0] == 'add' and s[1] == home: b(0x83, 0x44, 0x24, 0x28, s[2])
            elif s[0] == 'add': b(0x83, 0xc0 | NUM[s[1]], s[2])
            elif s[0] == 'load':
                b(0x8b, 0x05 | NUM['eax' if s[1] == home else s[1]] << 3); fix.append((len(code), None, 0x1000, CELLS + 4 * s[2])); code.extend(b'\0\0\0\0')
                if s[1] == home: put(home, 'eax')
            elif s[0] == 'read': to = 'eax' if s[1] == home else s[1]; b(0x8b, 0x45 | NUM[to] << 3, 0); s[1] == home and put(home, 'eax')
            elif s[0] == 'step': b(0x48, 0x83, 0xc5, 4)
            elif s[0] == 'peek':                                                                                             # lea rax,[cells]; mov ecx,at; mov eax,[rax+rcx*4]
                get('ecx', s[2]); b(0x48, 0x8d, 0x05); fix.append((len(code), None, 0x1000, CELLS)); code.extend(b'\0\0\0\0'); to = 'eax' if s[1] == home else s[1]; b(0x8b, NUM[to] << 3 | 4, 0x88)
                if s[1] == home: put(home, 'eax')
            else: ask(s[2]); put(s[1], 'eax')
        if end[0] == 'ret':
            if guard: b(0x48, 0x8b, 0x4c, 0x24, 0x20, 0x48, 0x31, 0xe1); cell(COOKIE, 0x48, 0x3b, 0x0d); jump([0x0f, 0x85], 'fail')  # mov rcx,[rsp+0x20]; xor rcx,rsp; cmp rcx,[cookie]; jne
            if isinstance(end[1], str): get('eax', end[1])
            else: number('eax', end[1])
            b(0x48, 0x83, 0xc4, 0x30, 0x5f, 0x5e, 0x5b, *([0x5d] if walks else []), 0xc3)
        elif end[0] == 'go':
            if end[1] != after or r.random() < 0.05: jump([0xe9], end[1])
        elif end[0] == 'switch':
            ask(end[1]); k = len(end[2]); b(0x83, 0xf8, k - 1); jump([0x0f, 0x87], end[3])                             # cmp eax,k-1; ja
            b(0x89, 0xc0, 0x48, 0x8d, 0x15); t = len(code); code.extend(b'\0\0\0\0'); b(0x48, 0x63, 0x0c, 0x82, 0x48, 0x01, 0xd1); where = len(code); b(0xff, 0xe1)
            tables.append((where, t, end[2]))
        else:
            what, on, to = end[1], end[2], end[3]                                                                            # `to` if it holds
            def compare(what):
                v = what[1]; yes = HOWS[what[2]][0] if len(what) > 2 else 4
                if what[0] == home: b(0x83 if v < 128 else 0x81, 0x7c, 0x24, 0x28); b(v) if v < 128 else code.extend(struct.pack('<I', v))
                elif v == 0 and yes == 4: b(0x85, 0xc0 | NUM[what[0]] * 9)
                elif v < 128: b(0x83, 0xf8 | NUM[what[0]], v)
                else: b(0x81, 0xf8 | NUM[what[0]]); code.extend(struct.pack('<I', v))
                return yes
            if what[0] == 'real':
                def number_in(k, reg): b(0x66, 0x0f, 0x6e, 0x44 | k << 3, 0x24, 0x28) if reg == home else b(0x66, 0x0f, 0x6e, 0xc0 | k << 3 | NUM[reg])   # movd xmm,reg
                first = what[5]; number_in(first, what[1])
                if what[2]:                                                                                                  # mov ecx,at; lea rax,[cells]
                    get('ecx', what[3]); b(0x48, 0x8d, 0x05); fix.append((len(code), None, 0x1000, CELLS)); code.extend(b'\0\0\0\0')
                    if not first: b(0x0f, 0x2e, 0x04, 0x88)                                                                    # ucomiss xmm0,[rax+rcx*4]
                    else: b(0xf3, 0x0f, 0x10, 0x04, 0x88, 0x0f, 0x2e, 0xc1)                                                    # movss xmm0,[rax+rcx*4]; ucomiss xmm0,xmm1
                else: number_in(1 - first, what[3]); b(0x0f, 0x2e, 0xc1)
                if what[4] in ('ne', 'eq'): jump([0x0f, 0x8a], to if what[4] == 'ne' else on); jump([0x0f, 0x85 if what[4] == 'ne' else 0x84], to)
                else: jump([0x0f, 0x80 | REALS[what[4]][0]], to)
                if on != after: jump([0xe9], on)
                continue
            if what[0] == 'ask': ask(what[1]); b(0x85, 0xc0); yes = 5
            elif what[0] in ('both', 'either'):
                yes = compare(what[1]); b(0x0f, 0x90 | yes, 0xc1); yes = compare(what[2]); b(0x0f, 0x90 | yes, 0xc2)
                b(0x84 if what[0] == 'both' else 0x08, 0xd1); yes = 5                                                       # setcc cl; setcc dl; test or or cl,dl
            else: yes = compare(what)
            if to == after and on != after: jump([0x0f, 0x80 | yes ^ 1], on)
            else:
                jump([0x0f, 0x80 | yes], to)
                if on != after: jump([0xe9], on)
    if guard: at['fail'] = len(code); ask(0); jump([0xe9], r.randrange(n))
    for p, to, base, far in fix: code[p:p + 4] = struct.pack('<i', (at[to] if to is not None else far - base) - (p + 4))
    text = ''; free = 0x10000
    for where, t, ways in tables:
        code[t:t + 4] = struct.pack('<i', free - 0x1000 - (t + 4)); text += ';' + ','.join(map(str, [0x1000 + where, free, free, len(ways)] + [(at[w] + 0x1000 - free) & 0xffffffff for w in ways])); free += 4 * len(ways)
    return bytes(code).hex() + text

class Done(Exception): pass
class World:
    """The answers to every question, the same for both; and what was called."""
    def __init__(w, seed, most): w.seed, w.most, w.seen, w.asked = seed, most, [], {}
    def note(w, x):
        w.seen.append(x)
        if len(w.seen) >= w.most: raise Done
    def call(w, i, v): w.note((i, v)); return 0
    def ask(w, i):
        k = w.asked.get(i, 0); w.asked[i] = k + 1; w.note((i,)); x = random.Random(hash((w.seed, i, k))); return x.choice([0, 0, 1, 1, 2, 3, 4, 5, 6, 7, 9, 30, 31, 34, 61, 64, 90, 124, 200, 0x7fffffff, 0x80000000, 0xfffffffd, 0xfffffffe, 0xffffffff])
    def load(w, k): return random.Random(hash((w.seed, k, len(w.seen), 7))).choice([0, 0, 1, 1, 2, 3, 5])
def holds(c, v, w):
    if c[0] == 'real':
        x, y = real(v[c[1]]), real(w.load(v[c[3]] & 0x3fffffff) if c[2] else v[c[3]])
        return REALS[c[4]][1](*((y, x) if c[5] else (x, y)))
    if c[0] in ('both', 'either'): x, y = holds(c[1], v, w), holds(c[2], v, w); return x and y if c[0] == 'both' else x or y
    return HOWS[c[2] if len(c) > 2 else 'e'][1](v[c[0]], c[1])
def walk(blocks, w, a, b):
    v = {'esi': a, 'edi': b, 'ebx': a, 'p': 0}; i = 0; idle = 0
    try:
        while True:
            steps, end = blocks[i]; idle += 1
            if idle > 5000: w.seen.append('idle'); return
            for s in steps:
                if s[0] == 'call': w.call(s[1], v[s[2]])
                elif s[0] == 'set': v[s[1]] = s[2]
                elif s[0] == 'move': v[s[1]] = v[s[2]]
                elif s[0] == 'add': v[s[1]] = v[s[1]] + (s[2] ^ 0x80) - 0x80 & 0xffffffff
                elif s[0] == 'read': v[s[1]] = w.load(v['p'])
                elif s[0] == 'step': v['p'] += 1
                elif s[0] == 'peek': v[s[1]] = w.load(v[s[2]] & 0x3fffffff)
                elif s[0] == 'load': v[s[1]] = w.load(s[2])
                else: v[s[1]] = w.ask(s[2])
            if end[0] == 'ret': w.seen.append(('ret', v[end[1]] if isinstance(end[1], str) else end[1])); return
            if end[0] == 'go': i = end[1]
            elif end[0] == 'switch': k = w.ask(end[1]); i = end[2][k] if k < len(end[2]) else end[3]
            else: c = end[1]; yes = w.ask(c[1]) != 0 if c[0] == 'ask' else holds(c, v, w); i = end[3] if yes else end[2]
    except Done: pass

# ---- The C. It is read into a tree and run.
TOKEN = re.compile(r'\s*(?:(\d+\.\d*(?:e[-+]?\d+)?f?|\d+e[-+]?\d+f?|0x[0-9a-f]+|\d+)|([A-Za-z_]\w*)|(<<=|>>=|&&|\|\||==|!=|<=|>=|\+\+|--|[-+*/&|^]=|<<|>>|[-+*/%&|^~!<>=?:;,(){}\[\]]))')
TYPES = {'int', 'uint', 'raw8', 'raw16', 'raw32', 'raw64', 'i8', 'i16', 'i32', 'i64', 'u8', 'u16', 'u32', 'u64', 'b32', 'b64', 'b8', 'bool', 'byte', 'char', 'short', 'ushort', 'void', 'undefined', 'float'}
LEVEL = {'||': 1, '&&': 2, '|': 3, '^': 4, '&': 5, '==': 6, '!=': 6, '<': 7, '>': 7, '<=': 7, '>=': 7, '<<': 8, '>>': 8, '+': 9, '-': 9, '*': 10, '/': 10, '%': 10}
class Bad(Exception): pass
def case_number(p):
    """A case literal or the parenthesized subtraction for the signed minimum."""
    grouped = p.peek() == '('
    if grouped: p.take()
    negative = p.peek() == '-' and p.take()
    n = p.take()
    if not isinstance(n, int): raise Bad('integer case expected')
    if p.peek() == 'LL': p.take()
    if negative: n = -n
    if grouped:
        p.take('-'); p.take(1); n -= 1; p.take(')')
    return n
class Reader:
    def __init__(p, text):
        p.t = []; i = 0; text = re.sub(r'/\*.*?\*/|//[^\n]*', ' ', text).rstrip()
        while i < len(text):
            m = TOKEN.match(text, i)
            if not m: raise Bad('not C: ' + text[i:i + 30])
            p.t.append((struct.unpack('<I', struct.pack('<f', float(m[1].rstrip('f'))))[0] if re.search(r'^\d+(\.|e)', m[1]) else int(m[1], 0)) if m[1] else m[2] or m[3]); i = m.end()
        p.i = 0
    def peek(p, k=0): return p.t[p.i + k] if p.i + k < len(p.t) else None
    def take(p, x=None):
        y = p.peek()
        if x is not None and y != x: raise Bad(f'{x} expected, {y} found at {p.t[max(0, p.i - 6):p.i + 4]}')
        p.i += 1; return y
    def primary(p):
        x = p.take()
        if x == '(':
            if p.peek() in TYPES:
                t = p.take()
                if p.peek() == '*': t += '*'
                while p.peek() == '*': p.take()
                p.take(')'); return ('cast', t, p.unary())
            y = p.expr()
            while p.peek() == ',': p.take(); y = (',', y, p.expr())
            p.take(')'); return y
        if isinstance(x, int): return ('n', x)
        if x in ('true', 'false'): return ('n', int(x == 'true'))
        if p.peek() == '(':
            p.take(); a = []
            while p.peek() != ')':
                a.append(p.expr())
                if p.peek() == ',': p.take()
            p.take(')'); return ('call', x, a)
        if not isinstance(x, str) or not re.match(r'[A-Za-z_]', x): raise Bad(f'{x} is no value')
        if p.peek() in ('++', '--'): return ('after', x, 1 if p.take() == '++' else -1)
        if x.startswith('g_14'): return p.global_(x)
        if p.peek() == '[': p.take(); y = p.expr(); p.take(']'); return ('mem', ('op', '+', ('v', x), y))
        return ('v', x)
    def global_(p, x):
        """`g_140020800`, or `g_140020800[v]`: cell number v from there."""
        if p.peek() != '[': return ('v', x)
        p.take(); y = p.expr(); p.take(']'); return ('row', x, y)
    def unary(p):
        x = p.peek()
        if x in ('!', '-', '~'): p.take(); return (x, p.unary())
        # `*(uint *)&g_140020800`: a cell, read as another type.
        if x == '*' and p.peek(1) == '(' and p.peek(4) == ')' and p.peek(5) == '&': y = p.peek(2); p.i += 6; z = p.global_(p.take()); return ('call', 'asfloat', [z]) if y == 'float' else ('cast', y, z)
        # `*(uint *)((i64)&g + (u64)v * 4)`: some cell. Only the low half of an address counts.
        if x == '*': p.take(); return ('mem', p.unary())
        if x == '&': p.take(); return ('addr', p.take())
        return p.primary()
    def binary(p, least):
        a = p.unary()
        while p.peek() in LEVEL and LEVEL[p.peek()] >= least: o = p.take(); b = p.binary(LEVEL[o] + 1); a = ('op', o, a, b)
        return a
    def expr(p):
        a = p.binary(1)
        if p.peek() == '?': p.take(); b = p.expr(); p.take(':'); return ('pick', a, b, p.expr())
        if p.peek() in ('=', '+=', '-=', '|=', '&=', '^='):
            if a[0] != 'v': raise Bad('a value is no place')
            o = p.take(); b = p.expr(); return ('=', a[1], b if o == '=' else ('op', o[0], a, b))
        return a
    def block(p):
        p.take('{'); l = []
        while p.peek() != '}': l.append(p.statement())
        p.take('}'); return ('{', l)
    def statement(p):
        x = p.peek()
        if x == '{': return p.block()
        if x == ';': p.take(); return ('{', [])
        if x == 'if':
            p.take(); p.take('('); c = p.expr(); p.take(')'); a = p.statement(); b = None
            if p.peek() == 'else': p.take(); b = p.statement()
            return ('if', c, a, b)
        if x == 'while': p.take(); p.take('('); c = p.expr(); p.take(')'); return ('while', c, p.statement())
        if x == 'do': p.take(); s = p.statement(); p.take('while'); p.take('('); c = p.expr(); p.take(')'); p.take(';'); return ('do', c, s)
        if x == 'for':
            p.take(); p.take('('); a = None if p.peek() == ';' else p.simple(); p.take(';'); c = ('n', 1) if p.peek() == ';' else p.expr(); p.take(';'); s = None if p.peek() == ')' else ('e', p.expr()); p.take(')'); return ('for', a, c, s, p.statement())
        if x == 'switch':
            p.take(); p.take('('); c = p.expr(); p.take(')'); p.take('{'); l = []; cases = {}
            while p.peek() != '}':
                if p.peek() == 'case': p.take(); k = case_number(p); p.take(':')
                elif p.peek() == 'default': p.take(); p.take(':'); k = 'default'
                else: l.append(p.statement()); continue
                if k in cases: raise Bad(f'case {k} twice')
                cases[k] = len(l)
            p.take('}'); return ('switch', c, l, cases)
        if x in ('break', 'continue'): p.take(); p.take(';'); return (x,)
        if x == 'goto': p.take(); y = p.take(); p.take(';'); return ('goto', y)
        if x == 'return': p.take(); y = None if p.peek() == ';' else p.expr(); p.take(';'); return ('return', y)
        if p.peek(1) == ':' and isinstance(x, str): p.take(); p.take(); return ('label', x)
        s = p.simple(); p.take(';'); return s
    def simple(p):
        if p.peek() in TYPES:
            t = p.take(); l = []
            while True:
                star = ''
                while p.peek() == '*': p.take(); star = '*'
                y = p.take()
                if p.peek() == '=': p.take(); l.append(('new', y, p.expr(), t + star))
                else: l.append(('new', y, None, t + star))
                if p.peek() != ',': return ('{all', l)
                p.take()
        return ('e', p.expr())
# Every number here has 32 bits. Of a type only the sign counts, and that it is short.
SIGNS = {'int', 'i32', 'i64', 'i8', 'i16', 'short', 'bool'}; SHORT = {'raw8': 8, 'u8': 8, 'i8': 8, 'byte': 8, 'char': 8, 'bool': 8, 'raw16': 16, 'u16': 16, 'i16': 16, 'short': 16, 'ushort': 16}
OPS = {'+': lambda a, b: a + b, '-': lambda a, b: a - b, '*': lambda a, b: a * b, '/': lambda a, b: a // b if b else 0, '%': lambda a, b: a % b if b else 0, '|': lambda a, b: a | b, '&': lambda a, b: a & b, '^': lambda a, b: a ^ b, '==': lambda a, b: int(a & 0xffffffff == b & 0xffffffff),
       '!=': lambda a, b: int(a & 0xffffffff != b & 0xffffffff), '<': lambda a, b: int(a < b), '>': lambda a, b: int(a > b), '<=': lambda a, b: int(a <= b), '>=': lambda a, b: int(a >= b), '<<': lambda a, b: a << (b & 63), '>>': lambda a, b: a >> (b & 63)}
class C:
    """One run. A statement gives None if it goes on, or why it does not: 'break', 'continue', ('goto', label), 'return'."""
    def __init__(c, tree, w, v, types): c.tree, c.w, c.v, c.idle, c.known, c.names, c.types = tree, w, v, 0, {}, {}, types
    def wide(c, x):
        """How far one step goes if `x` is a pointer, else 0."""
        k = x[0]
        if k in ('v', '=', 'after'): t = c.types.get(x[1], '')
        elif k == 'cast': t = x[1]
        elif k == 'op' and x[1] in '+-': a, b = c.wide(x[2]), c.wide(x[3]); return 0 if a and b else a or b
        elif k == 'pick': return c.wide(x[2]) or c.wide(x[3])
        else: return 0
        return SHORT.get(t[:-1], 64 if '64' in t else 32) // 8 if t.endswith('*') else 0
    def real(c, x):
        k = x[0]
        if k in ('v', '=', 'after'): return c.types.get(x[1]) == 'float'
        if k == 'cast': return x[1] == 'float'
        if k == 'row': return c.types['row'] == 'float'
        if k == 'mem': return x[1][0] == 'cast' and x[1][1] == 'float*' or x[1][0] in ('v', '=') and c.types.get(x[1][1]) == 'float*'
        if k == ',': return c.real(x[2])
        return k == 'pick' and (c.real(x[2]) or c.real(x[3])) or k == 'call' and x[1] == 'asfloat'
    def signed(c, x):
        k = x[0]
        if k == 'n': return x[1] <= 0x7fffffff
        if k == ',': return c.signed(x[2])
        if k == 'call' and x[1] == 'asint': return True
        if k == 'v': return c.types.get('g' if x[1].startswith('g_14') else x[1]) in SIGNS
        if k == 'row': return c.types['row'] in SIGNS
        # What is read through a pointer has the type that this points to.
        if k == 'mem': y = x[1]; return y[0] == 'cast' and y[1].endswith('*') and y[1][:-1] in SIGNS or y[0] == 'v' and c.types.get(y[1], '').rstrip('*') in SIGNS or y[0] == 'op' and any(c.signed(('mem', z)) for z in y[2:])
        if k == 'cast': return x[1] in SIGNS or x[1] in SHORT
        if k == 'op': return x[1] in LEVEL and LEVEL[x[1]] in (1, 2, 6, 7) or (c.signed(x[2]) if x[1] in ('<<', '>>') else c.signed(x[2]) and c.signed(x[3]))
        if k == 'pick': return c.signed(x[2]) and c.signed(x[3])
        if k in ('=', 'after'): return c.types.get(x[1]) in SIGNS
        return k == '!' or k in '-~' and c.signed(x[1])
    def val(c, x):
        k = x[0]
        if k == 'n': return x[1] & 0xffffffff
        if k == 'cast' and x[1] == 'float' and not c.real(x[2]): raise Bad('a number is converted')
        if k == 'cast': y = c.val(x[2]); n = SHORT.get(x[1], 32); y &= (1 << n) - 1; return y if x[1] not in SIGNS or y >> (n - 1) == 0 else y - (1 << n) & 0xffffffff
        if k == 'addr': return int(x[1][2:], 16) & 0xffffffff
        if k == 'row': return c.w.load(((int(x[1][2:], 16) - 0x140000000 - CELLS) // 4 + c.val(x[2])) & 0x3fffffff)
        if k == 'mem': return c.w.load(((c.val(x[1]) - 0x40000000 - CELLS) & 0xffffffff) // 4)
        if k == 'v':
            if x[1].startswith('g_14'): return c.w.load((int(x[1][2:], 16) - 0x140000000 - CELLS) // 4)
            if x[1] not in c.v: raise Bad(f'{x[1]} is read before it is declared')
            y = c.v[x[1]]
            if y is None: raise Bad(f'{x[1]} is read before it is set')
            return y
        if k == 'call':
            if x[1].startswith('FUN_') and any(y[0] == 'row' and c.real(y) for y in x[2]): raise Bad('a floating number is converted')
            a = [c.val(y) for y in x[2]]
            if x[1] == 'FUN_140020000': return c.w.call(*a)
            if x[1] == 'FUN_140020010': return c.w.ask(*a)
            if x[1] == 'NAN': y = real(a[0]); return int(y != y)
            if x[1] in ('asfloat', 'asint', 'asuint'): return a[0]
            raise Bad('calls ' + x[1])
        if k == 'op':
            if x[1] == '&&': return int(c.val(x[2]) != 0 and c.val(x[3]) != 0)
            if x[1] == '||': return int(c.val(x[2]) != 0 or c.val(x[3]) != 0)
            a, b = c.val(x[2]), c.val(x[3])
            if c.real(x[2]) or c.real(x[3]):
                if x[1] not in LEVEL or LEVEL[x[1]] not in (6, 7): raise Bad('calculates with floating numbers')
                a, b = real(a), real(b); return int({'==': a == b, '!=': a != b, '<': a < b, '>': a > b, '<=': a <= b, '>=': a >= b}[x[1]])
            if x[1] in ('<', '>', '<=', '>=', '/', '%') and c.signed(x[2]) and c.signed(x[3]): a, b = SIGNED(a), SIGNED(b)
            if x[1] == '>>' and c.signed(x[2]): a = SIGNED(a)
            if x[1] in '+-':
                p, q = c.wide(x[2]), c.wide(x[3])
                if p and q: return (a - b & 0xffffffff) // p
                if p: b *= p
                elif q: a *= q
            return OPS[x[1]](a, b) & 0xffffffff
        if k == ',': c.val(x[1]); return c.val(x[2])
        if k == 'pick': return c.val(x[2]) if c.val(x[1]) else c.val(x[3])
        if k == '=':
            if x[2][0] == 'row' and c.real(x[2]) != (c.types.get(x[1]) == 'float'): raise Bad('a floating number is converted')
            y = c.val(x[2])
            if x[1] not in c.v: raise Bad(f'{x[1]} is set and not declared')
            if c.types.get(x[1]) != 'float': y = c.val(('cast', c.types.get(x[1], 'raw64'), ('n', y)))
            c.v[x[1]] = y; return y
        if k == 'after': y = c.v[x[1]]; c.v[x[1]] = y + x[2] * (c.wide(x) or 1) & 0xffffffff; return y
        y = c.val(x[1]); return int(y == 0) if k == '!' else (-y if k == '-' else ~y) & 0xffffffff
    def has(c, s, label):
        k = (id(s), label)
        if k not in c.known:
            t = s[0]; c.known[k] = t == 'label' and s[1] == label or t == '{' and any(c.has(y, label) for y in s[1]) or t == 'if' and (c.has(s[2], label) or s[3] is not None and c.has(s[3], label)) \
                or t in ('while', 'do') and c.has(s[2], label) or t == 'for' and c.has(s[4], label) or t == 'switch' and any(c.has(y, label) for y in s[2])
        return c.known[k]
    def list(c, l, to, start=0):
        i = start
        # What is declared in a list is there in all of it, also for somebody who jumps past the place. It has no value then, and none of the last time.
        if id(l) not in c.names: c.names[id(l)] = [(y[1], y[3]) for s in l for y in (s[1] if s[0] == '{all' else [s]) if y[0] == 'new']
        for x, t in c.names[id(l)]: c.v[x] = None; c.types[x] = t
        while True:
            if to is not None:
                while i < len(l) and not c.has(l[i], to): i += 1
            if i >= len(l): return None
            r = c.run(l[i], to); to = None
            if isinstance(r, tuple) and any(c.has(y, r[1]) for y in l): to, i = r[1], 0; continue
            if r is not None: return r
            i += 1
    def loop(c, s, body, test, step, first, to):
        begin = to is None and first
        while True:
            c.idle += 1
            if c.idle > 5000: c.w.seen.append('idle'); raise Done
            if begin and not c.val(test): return None
            begin = True; r = c.run(body, to); to = None
            while isinstance(r, tuple) and c.has(body, r[1]): r = c.run(body, r[1])
            if r == 'break': return None
            if r not in (None, 'continue'): return r
            if step: c.run(step, None)
            if not first and not c.val(test): return None
            begin = first
    def run(c, s, to):
        k = s[0]
        if k == '{': return c.list(s[1], to)
        if k == '{all':
            for y in s[1]: c.run(y, None)
            return None
        if k == 'e': c.val(s[1]); return None
        if k == 'new' and s[2] is not None and s[2][0] == 'row' and c.real(s[2]) != (s[3] == 'float'): raise Bad('a floating number is converted')
        if k == 'new': c.types[s[1]] = s[3]; c.v[s[1]] = None if s[2] is None else c.val(s[2] if s[3] == 'float' else ('cast', s[3], s[2])); return None
        if k == 'label': return None
        if k == 'if':
            if to is not None: return c.run(s[2] if c.has(s[2], to) else s[3], to)
            return c.run(s[2], None) if c.val(s[1]) else c.run(s[3], None) if s[3] is not None else None
        if k == 'while': return c.loop(s, s[2], s[1], None, True, to)
        if k == 'do': return c.loop(s, s[2], s[1], None, False, to)
        if k == 'for':
            if to is None and s[1]: c.run(s[1], None)
            return c.loop(s, s[4], s[2], s[3], True, to)
        if k == 'switch':
            start = 0
            if to is None:
                y = c.val(s[1]); start = {k if k == 'default' else k & 0xffffffff: z for k, z in s[3].items()}.get(y, s[3].get('default'))
                if start is None: return None
            r = c.list(s[2], to, start); return None if r == 'break' else r
        if k == 'goto':
            c.idle += 1
            if c.idle > 5000: c.w.seen.append('idle'); raise Done
            return ('goto', s[1])
        if k == 'return': c.w.seen.append(('ret', c.val(s[1]) if s[1] else None)); return 'return'
        return k
def flat(s, seen):
    if s is None: return
    if s[0] == 'label': seen.append(s[1])
    for x in s[1:]:
        if isinstance(x, tuple): flat(x, seen)
        elif isinstance(x, list): [flat(y, seen) for y in x if isinstance(y, tuple)]
def check(blocks, text, runs):
    """What is wrong, or None. The text does not say whether a cell of the program is declared with a sign: one of the two has to be right in all runs. Nor
    what a row of cells has, `g_140020800[v]`, which can be floating numbers as well."""
    first = None
    for row in ('uint', 'int', 'float') if re.search(r'\bg_14\w+\[', text) else ('uint',):
        for cell in 'uint', 'int':
            e = check_as(blocks, text, runs, cell, row)
            if not e: return None
            first = first or e
    return first
def check_as(blocks, text, runs, cell, row):
    m = re.match(r'\w+ \*?FUN_140001000\((\w+) \*?a1, (\w+) \*?a2\) ', text)
    if not m: return 'no head: ' + text[:60]
    try:
        p = Reader(text[m.end():]); tree = p.block(); labels = []; flat(tree, labels)
        if len(labels) != len(set(labels)): return 'a label stands twice'
        for seed in range(runs):
            a = World(seed, 150); walk(blocks, a, seed % 3, seed % 2); b = World(seed, 150)
            c = C(tree, b, {'a1': seed % 3, 'a2': seed % 2}, {'a1': m[1], 'a2': m[2], 'g': cell, 'row': row})
            try:
                r = c.run(tree, None)
                if r != 'return': return f'ends with {r} (answers {seed})'
            except Done: pass
            if a.seen != b.seen:
                # Going round without doing anything looks different in both, and is the same.
                # One of them may give up earlier, in a loop that takes a long time: then only what both have done until there says something.
                p, q = [x[:-1] if x and x[-1] == 'idle' else x for x in (a.seen, b.seen)]
                if (p is not a.seen or q is not b.seen) and (p == q or p is not a.seen and q[:len(p)] == p or q is not b.seen and p[:len(q)] == q): continue
                k = next((i for i, (x, y) in enumerate(zip(a.seen, b.seen)) if x != y), min(len(a.seen), len(b.seen))); return f'answers {seed}, step {k}: the machine {a.seen[k:k + 1]}, the C {b.seen[k:k + 1]}'
    except Bad as e: return str(e)
    except RecursionError: return 'too deep for this script'
def part(k, count, seed, most):
    import time
    sys.setrecursionlimit(20000); r = random.Random(seed * 1000 + k); made = [make(r, most) for _ in range(count)]; code = [assemble(r, x) for x in made]; first = 0; prog = os.environ.get('PROG', os.environ.get('TMP', '/tmp') + '/anew')
    if os.environ.get('ONLY'): first = int(os.environ['ONLY'].split(':')[1]); made, code = made[first:first + 1], code[first:first + 1]; count = 1
    t = time.time(); p = subprocess.run([prog, '-', '-', '-', 'graphs'], input='\n'.join(code) + '\n', capture_output=True, text=True, timeout=float(os.environ.get('LIMIT', 10)) + count / 100); out = re.split(r'(?m)^@', p.stdout)[1:]
    if len(out) != count: print(f'part {k}: {len(out)} of {count} came out: {p.stderr[-300:]}'); open(os.environ.get('TMP', '/tmp') + f'/graphs.bad{k}', 'w').write(code[len(out)] if len(out) < count else ''); return 1
    why, bad, gotos, levels, lines, switches, whiles = {}, [], 0, 0, 0, 0, 0
    for number, (x, text) in enumerate(zip(made, out), first):
        head, text = text.split('\n', 1)
        if head: why[head] = why.get(head, 0) + 1; continue
        try: e = check(x, text, 12)
        except (ValueError, IndexError, KeyError) as no: e = f'the C cannot be read: {no}'
        gotos += text.count('goto '); switches += text.count('switch ('); whiles += len(re.findall(r'(?m)^ *(?:while \((?!true)|for \()', text)); s = [l for l in text.split('\n') if len(l.strip()) > 1]; lines += len(s); levels += sum((len(l) - len(l.lstrip())) // 2 for l in s)
        if e: bad.append((len(x), e, x, text, number))
    bad.sort(key=lambda y: y[0]); print('part', k, count, len(bad), sum(why.values()), gotos, lines, levels, sum(len(x) for x in made), switches, whiles)
    for y in bad[:int(os.environ.get('SHOW_', 3))]: print(f'BAD {y[0]} blocks, ONLY={k + 1}:{y[4]}: {y[1]}\n' + '\n'.join(f'  // {i}: {z}' for i, z in enumerate(y[2])) + '\n' + y[3])
    for y, z in why.items(): print('why', z, y)
    return 0
def main():
    a = [int(x) for x in sys.argv[1:]] + [2000, 1, 40, 3][len(sys.argv) - 1:]
    if os.environ.get('PART'): sys.exit(part(int(os.environ['PART']) - 1, *a[:3]))
    parts = [int(os.environ['ONLY'].split(':')[0]) - 1] if os.environ.get('ONLY') else range(4)
    ps = [subprocess.Popen([sys.executable, __file__] + [str(a[0] // 4)] + sys.argv[2:], env=dict(os.environ, PART=str(k + 1), SHOW_=str(a[3])), stdout=subprocess.PIPE, text=True) for k in parts]
    outs = [p.communicate()[0] for p in ps]; sums = [0] * 9; ok = 0; bad = []; whys = {}
    for o in outs:
        for l in re.split(r'(?m)^(?=BAD |why |part )', o):
            if l.startswith('part ') and ':' not in l.split('\n')[0]: ok += 1; sums = [x + int(y) for x, y in zip(sums, l.split()[2:11])]
            elif l.startswith('part '): print(l.strip())
            elif l.startswith('why '): w = l.strip().split(' ', 2); whys[w[2]] = whys.get(w[2], 0) + int(w[1])
            elif l.startswith('BAD '): bad.append((int(l.split()[1]), l))
    bad.sort(key=lambda y: y[0]); text = ''.join(l for _, l in bad[:a[3]]); print(text, end='')
    if os.environ.get('OUT') and bad: open(os.environ['OUT'], 'w').write(bad[0][1])
    n, d, no, gotos, lines, levels, blocks, switches, whiles = sums; print(f'parts {ok} of {len(parts)}, functions {n}, blocks {blocks}, different {d}, refused {no}' + (f' ({"; ".join(f"{y} {x}" for x, y in whys.items())})' if whys else ''))
    if os.environ.get('STYLE'): print(f'switches {switches}, while {whiles}, gotos {gotos}, lines {lines}, levels {levels / max(lines, 1):.2f}')
    sys.exit(ok < len(parts) or d > 0 or n == 0)
main()
