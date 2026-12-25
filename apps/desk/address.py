#!/usr/bin/env python3
"""address.py PROGRAM ADDRESS: writes the address of a server into a finished Bedrock, for Windows, Linux or macOS, so that it does not ask for one. An address of "" takes it out again.
Nothing else in the file changes. On macOS it has to be signed again behind this."""
import re, sys
MARK = b'desk-server-address:'; ROOM = 100
def main():
    path, address = sys.argv[1:3]; a = address.encode()
    if a and not re.fullmatch(rb'[A-Za-z0-9.-]+(:[0-9]+)?', a) or len(a) >= ROOM: sys.exit(f'address.py: `{address}` is no address of a server')
    d = open(path, 'rb').read(); at = [m.start() for m in re.finditer(re.escape(MARK) + rb'[A-Za-z0-9.:-]{0,99}#', d)]
    if len(at) != 1: sys.exit(f'address.py: {path} has {len(at)} places for an address, and should have one')
    i = at[0] + len(MARK)
    with open(path, 'r+b') as f: f.seek(i); f.write(a + b'#' * (ROOM - len(a)))
if __name__ == '__main__': main()
