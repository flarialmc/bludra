#!/usr/bin/env python3
"""truth.py LIBRARY C WHICH: whether the C that the new engine has made of cases.cc has the names that stand beside each function there, and nowhere others. C is what `anew ... c port=none` prints."""
import collections, os, re, subprocess, sys
WORDS = {'std::string::~string(': '~string', 'std::string::data(': 'data', 'std::string::size(': 'size', 'shared_ptr::release(': 'release', 'shared_ptr::release_set(': 'release', 'ref_count::add(': 'add',
         'ref_count::copy(': 'add', 'ref_count::add_weak(': 'add_weak', 'ref_count::copy_weak(': 'add_weak', 'static_uninitialized(': 'once', 'meta_any::cast(': 'cast', 'meta_any::try_cast(': 'try_cast'}
def main(lib, c, which):
    here = os.path.dirname(os.path.abspath(__file__)); want = {}
    for l in open(here + '/cases.cc'):
        m = re.match(r'C .*?\b([ch]_\w+)\(.*//:(.*)$', l)
        if m: want[m[1]] = sorted(m[2].split())
    at = {}
    for l in subprocess.run([os.environ.get('NM', 'nm'), '-D', '--defined-only', lib], capture_output=True, text=True).stdout.splitlines():
        a, _, n = l.split()[:3]
        if n in want: at[int(a, 16) + 0x100000] = n
    text = {}
    for x in re.split(r'^// ---- ', open(c, errors='replace').read(), flags=re.M)[1:]:
        h, _, b = x.partition('\n'); text[int(h.split()[0], 16)] = b
        if int(h.split()[0], 16) + 0x100000 in at: text[int(h.split()[0], 16) + 0x100000] = b
    bad = 0; n = collections.Counter()
    for a, name in sorted(at.items()):
        b = text.get(a, ''); have = sorted(w for t, w in WORDS.items() for _ in range(b.count(t)))
        # -Oz calls what the others have in line, and takes pieces out: there it is enough that no name is wrong.
        if which.endswith('Oz') and not collections.Counter(have) - collections.Counter(want[name]): n[name[0]] += 1; continue
        if not b or 'refused' in b[:40]: print(f'{which}: {name} has no C: {b[:80].strip()}'); bad += 1; continue
        # One end of an array is a loop.
        if have != want[name]: bad += 1; print(f'{which}: {name} wants {want[name]} and has {have}\n' + '\n'.join('    ' + l for l in b.split('\n')[:34]))
        else: n[name[0]] += 1
    gone = set(want) - set(at.values())
    if gone: print(f'{which}: not in the library: {sorted(gone)}'); bad += 1
    print(f'{which}: right {n["c"]} with names and {n["h"]} without, wrong {bad}'); return 1 if bad else 0
if __name__ == '__main__': sys.exit(main(*sys.argv[1:4]))
