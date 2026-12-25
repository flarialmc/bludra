"""words.py ELF LIST: which instructions stand where functions were refused: LIST is what mode `refused` prints. By reason and kind of instruction, registers left out: how many, one word and an address."""
import collections, struct, sys
d = open(sys.argv[1], 'rb').read()
off, n = struct.unpack_from('<Q', d, 32)[0], struct.unpack_from('<H', d, 56)[0]
load = [struct.unpack_from('<IIQQQQQQ', d, off + 56 * i) for i in range(n)]
load = [(p[3], p[2], p[5]) for p in load if p[0] == 1]
def word(a):
    for at, where, size in load:
        if at <= a < at + size - 3: return struct.unpack_from('<I', d, where + a - at)[0]
c, first = collections.Counter(), {}
for l in open(sys.argv[2]):
    f = l.split()
    if len(f) < 7 or f[1] == '0': continue
    w = word(int(f[2], 16)); k = (f[1], None if w is None else w & 0xffe0fc00)
    c[k] += 1; first.setdefault(k, (w, f[0], f[2]))
for k, m in c.most_common(150): print(m, 'reason', k[0], '%08x' % first[k][0] if first[k][0] is not None else '-', 'in', first[k][1], 'at', first[k][2])
