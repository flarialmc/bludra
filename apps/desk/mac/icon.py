"""icon.py OUT.png: the icon, 1024 x 1024: a few lines of code on a dark stone. No packages needed."""
import struct, sys, zlib
N = 1024
px = bytearray(N * N * 4)
def rounded(x, y, w, h, r, top, bottom):
    for j in range(max(0, int(y)), min(N, int(y + h) + 1)):
        t = (j - y) / h
        color = [a + (b - a) * t for a, b in zip(top, bottom)]
        for i in range(max(0, int(x)), min(N, int(x + w) + 1)):
            dx = max(x + r - i - .5, i + .5 - (x + w - r), 0); dy = max(y + r - j - .5, j + .5 - (y + h - r), 0)
            a = min(1, max(0, r - (dx * dx + dy * dy) ** .5 + .5))
            if a <= 0: continue
            k = (j * N + i) * 4; old = px[k + 3] / 255; new = a + old * (1 - a)
            for c in range(3): px[k + c] = int((color[c] * a + px[k + c] * old * (1 - a)) / new + .5)
            px[k + 3] = int(new * 255 + .5)
def bar(x, y, w, rgb): rounded(x, y, w, 62, 31, rgb, rgb)
rounded(100, 100, 824, 824, 186, (52, 60, 74), (24, 27, 33))
violet, blue, white, orange, teal = (183, 155, 214), (127, 180, 240), (211, 215, 222), (226, 163, 111), (111, 192, 181)
bar(226, 262, 150, teal); bar(412, 262, 330, blue)
bar(306, 382, 110, violet); bar(452, 382, 236, white)
bar(386, 502, 260, blue); bar(682, 502, 116, orange)
bar(306, 622, 180, white)
bar(226, 742, 210, violet)
rows = b"".join(b"\0" + bytes(px[j * N * 4:(j + 1) * N * 4]) for j in range(N))
part = lambda name, data: struct.pack(">I", len(data)) + name + data + struct.pack(">I", zlib.crc32(name + data))
open(sys.argv[1], "wb").write(b"\x89PNG\r\n\x1a\n" + part(b"IHDR", struct.pack(">IIBBBBB", N, N, 8, 6, 0, 0, 0)) + part(b"IDAT", zlib.compress(rows, 9)) + part(b"IEND", b""))
