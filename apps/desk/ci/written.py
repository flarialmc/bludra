#!/usr/bin/env python3
"""written.py LOG: did the keys that window.sh and window.ps1 press arrive at server.py as they should? Exit status 1 if not."""
import json, sys
got = [(p, json.loads(b)) for p, b in (l.split(' ', 1) for l in open(sys.argv[1]))]
searched = [b['text'] for p, b in got if p == '/v1/search']; got = [(p, b) for p, b in got if p != '/v1/search']
got = [(p, b.get('at'), b.get('name'), b.get('was')) for p, b in got]
want = [('/v1/name', '0x140001100', 'Oven::double', '-'), ('/v1/name', '0x140001100', 'Oven::twice', 'Oven::theirs'),
        # The search has put the caret on a call of this function, so that is what N names.
        ('/v1/name', '0x140001000', 'Oven::loop', '-')]
for g in got: print('written:', *g)
if got != want: sys.exit(f'should have been: {want}')
if searched[-1:] != ['FUN_140001000(3']: sys.exit(f'searched for: {searched}')
print('ok: all names arrived, the second one knowing what somebody else had written meanwhile, the third one behind a search')
