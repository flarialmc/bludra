#!/usr/bin/env python3
"""carry.py PROGRAM... [--stores DIR]: put the libraries of types at the end of gb and gbd, packed, so that they come with the program (pkg/carry). Again on a program that has them: the old
ones are replaced. With --stores also the signatures of open libraries in DIR (libraries.sigs, .dll, android.*: docs/DEPLOY.md, *Names and prototypes of libraries*), 23 MB more.
--key says which libraries of types these are, --list PROGRAM says what one carries, --bare PROGRAM takes it off again."""
import hashlib, lzma, os, struct, sys, zlib
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TYPES = ('tools/winapi/win64.types', 'tools/winapi/ndk.types', 'tools/oracle/flirt/libraries.types', 'tools/oracle/flirt/android.types')
LICENCES = ('tools/winapi/LICENSES.md', 'tools/oracle/flirt/licences.txt')
STORES = ('libraries.sigs', 'libraries.dll', 'android.sigs', 'android.dll')

def body(d):
    """The program without what it carries, and that."""
    if d[-32:-24] != b'gbcarry1': return d, b''
    all_ = struct.unpack('<Q', d[-16:-8])[0]
    return d[:-32 - all_], d[-32 - all_:]
def samples(d): return zlib.crc32(b''.join(d[(len(d) - 512) * i // 15:][:512] for i in range(16)) if len(d) > 512 else d * 16)
def make(stores):
    files = [(os.path.basename(p), lzma.open(f'{ROOT}/{p}.xz').read()) for p in TYPES]
    files.append(('licences.txt', b'\n\n'.join(open(f'{ROOT}/{p}', 'rb').read() for p in LICENCES)))
    if stores:
        known = dict(reversed(l.split()) for l in open(f'{ROOT}/tools/oracle/flirt/stores.sha256'))
        for n in STORES:
            d = open(f'{stores}/{n}', 'rb').read()
            if hashlib.sha256(d).hexdigest() != known[n]: sys.exit(f'{stores}/{n} is not the one of stores.sha256')
            files.append((n, d))
        for n, d in files:
            if n in known and n != 'licences.txt' and hashlib.sha256(d).hexdigest() != known[n]: sys.exit(f'{n} of the repository does not belong to these stores')
    data, rows = b'', b''
    for n, d in files:
        z = zlib.compress(d, 9)
        rows += struct.pack('<48sQQQ32sQ16x', n.encode(), len(d), len(z), len(data), hashlib.sha256(d).digest(), samples(d)); data += z
    return data + rows + b'gbcarry1' + struct.pack('<QQ', len(files), len(data) + len(rows)) + hashlib.sha256(rows).digest()[:8]
def put(path, d):
    new = f'{path}.new{os.getpid()}'
    with open(new, 'wb') as f: f.write(d)
    os.chmod(new, os.stat(path).st_mode & 0o7777); os.replace(new, path)
def main(a):
    stores = None
    if '--stores' in a: i = a.index('--stores'); stores = a[i + 1]; del a[i:i + 2]
    if a and a[0] == '--list':
        for p in a[1:]:
            _, c = body(open(p, 'rb').read()); n = struct.unpack('<Q', c[-24:-16])[0] if c else 0
            for i in range(n): r = c[len(c) - 32 - (n - i) * 128:][:128]; s = struct.unpack('<QQ', r[48:64]); print(r[:48].rstrip(b'\0').decode(), s[0], s[1], r[72:104].hex())
        return
    if a and a[0] == '--key':
        print(hashlib.sha256(b''.join(open(f'{ROOT}/{p}.xz', 'rb').read() for p in TYPES)).hexdigest()[:16])
        return
    if a and a[0] == '--bare':
        for p in a[1:]: put(p, body(open(p, 'rb').read())[0])
        return
    if not a: sys.exit(__doc__)
    tail = make(stores)
    for p in a:
        d, _ = body(open(p, 'rb').read())
        if d[:4] != b'\x7fELF': sys.exit(f'{p} is no program')
        put(p, d + tail)
        print(f'{p} carries {len(tail):,} bytes')
main(sys.argv[1:])
