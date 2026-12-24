"""icon.py OUT.ico: the icon of ../mac/icon.py in four sizes."""
import os, struct, subprocess, sys, tempfile, zlib
here = os.path.dirname(os.path.abspath(__file__))
with tempfile.TemporaryDirectory() as d:
    subprocess.run([sys.executable, "-I", os.path.join(here, "..", "mac", "icon.py"), d + "/i.png"], check=True)
    data = open(d + "/i.png", "rb").read()
raw = zlib.decompress(data[data.index(b"IDAT") + 4:data.index(b"IEND") - 8]); N = 1024
def png(s):
    k = N // s; rows = bytearray()
    for y in range(s):
        rows.append(0)
        for x in range(s):
            sums = [0, 0, 0, 0]
            for j in range(k):
                at = (y * k + j) * (N * 4 + 1) + 1 + x * k * 4
                for i in range(at, at + k * 4, 4):
                    a = raw[i + 3]; sums[3] += a
                    for c in range(3): sums[c] += raw[i + c] * a
            rows += bytes([sums[c] // sums[3] if sums[3] else 0 for c in range(3)] + [sums[3] // (k * k)])
    part = lambda n, b: struct.pack(">I", len(b)) + n + b + struct.pack(">I", zlib.crc32(n + b))
    return b"\x89PNG\r\n\x1a\n" + part(b"IHDR", struct.pack(">IIBBBBB", s, s, 8, 6, 0, 0, 0)) + part(b"IDAT", zlib.compress(bytes(rows), 9)) + part(b"IEND", b"")
images = [(s, png(s)) for s in (16, 32, 64, 256)]; at = 6 + 16 * len(images); head = struct.pack("<HHH", 0, 1, len(images))
for s, b in images: head += struct.pack("<BBBBHHII", s % 256, s % 256, 0, 0, 1, 32, len(b), at); at += len(b)
open(sys.argv[1], "wb").write(head + b"".join(b for _, b in images))
