#!/usr/bin/env python3
"""written.py LOG: did the keys that window.sh and window.ps1 press arrive at server.py as they should? Exit status 1 if not."""
import json, sys
got = [(p, json.loads(b)) for p, b in (l.split(' ', 1) for l in open(sys.argv[1]))]
got = [(p, b.get('at'), b.get('name'), b.get('was')) for p, b in got]
want = [('/v1/name', '0x140001100', 'Oven::double', '-'), ('/v1/name', '0x140001100', 'Oven::twice', 'Oven::theirs')]
for g in got: print('written:', *g)
if got != want: sys.exit(f'should have been: {want}')
print('ok: both names arrived, the second one knowing what somebody else had written meanwhile')
