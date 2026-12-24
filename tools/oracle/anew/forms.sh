#!/usr/bin/env bash
# forms.sh: every line of docs/IDENTITIES.md, and divisions as compilers write them, made by the functions of pkg/anew: is what comes out right, and are both sides
# one value then? The second answer goes into $TMP/verdicts.page, and from tools/oracle/rules/anew.txt into the page. BUILD=0 does not build. SHOW=N lines of those that are not one, SEED= and COUNT= for other and more cases. Exit status 1 if something is wrong.
main() {
  set -euo pipefail
  here=$(cd "$(dirname "$0")" && pwd)
  [ "${BUILD:-1}" = 0 ] || "$here/build.sh" 2>&1 | { grep -v '^ok\|^warn' || true; } | tail -20 | cut -c1-240
  python3 "$here/cases.py" "$TMP/cases" "$TMP/names"
  "$TMP/anew" - - - forms < "$TMP/cases" > "$TMP/verdicts"
  python3 - "$TMP/names" "$TMP/verdicts" "${SHOW:-12}" <<'P'
import sys
names = {int(l.split(';', 2)[0]): l.rstrip('\n').split(';', 2)[1:] for l in open(sys.argv[1])}; got = {}
for l in open(sys.argv[2]):
    k, cases, one, bad, two, wrong = l.rstrip('\n').split(';', 5); got[int(k)] = int(cases), int(one), int(bad), two, wrong
bad = sum(v[2] for v in got.values()); shown = 0
for k, (cases, one, no, two, wrong) in got.items():
    if no: print(f'WRONG in {no} of {cases}: {names[k][1]}\n    {wrong}')
full = [k for k, v in got.items() if v[0] == v[1]]
print(f'{sum(v[0] for v in got.values()):,} cases of {len(got)} lines, {bad} wrong; {len(full)} lines always come to one value; {len(names) - len(got)} lines cannot be made with whole bytes')
for k in (1000, 1001): print(f'{names[k][1]}: {got[k][1]} of {got[k][0]} come to one value' + (f'; not: {got[k][3]}' if got[k][3] else ''))
for k, v in got.items():
    if v[1] < v[0] and k < 1000 and shown < int(sys.argv[3]): shown += 1; print(f'{v[1]} of {v[0]}: {names[k][1]}\n    {v[3]}')
# What the page says about anew: for each line in how many of its cases both sides are one value.
with open(sys.argv[2] + '.page', 'w') as f:
    for k, (what, text) in names.items():
        if k < 1000: f.write((f'{got[k][1]}/{got[k][0]}' if k in got else '-') + '\t' + text + '\n')
sys.exit(bad > 0)
P
}
main "$@"; exit
