#!/usr/bin/env python3
"""server.py PORT LOG: a server with a small made-up program, for trying the window without a gbd. It speaks as much of docs/API as the window asks.
SLOW=SECONDS in the environment: so long the list of functions takes.
What is written to it, and what is searched for, goes into the file LOG, a line for each: the path and the body. The first name for 0x140001100 is refused, as if somebody else had been faster."""
import json, os, re, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit
P = 'made-up'
C = {
    0x140001000: 'int FUN_140001000(int a1) {\n  int v1 = 0;\n  if (a1 > 3) v1 = FUN_140001100(a1, "too many cakes");\n  g_140005000 += v1;\n  return v1;\n}\n',
    0x140001100: 'int FUN_140001100(int a1, char *a2) {\n  puts(a2);\n  return a1 * 2;\n}\n',
    0x140001180: 'void FUN_140001180(S_140001180_0 *a1, raw64 a2) {\n  if (static_uninitialized(&g_140005000)) FUN_140001000(1);\n  // on unwind: FUN_140001100(a1)\n  a1->f_24 = (byte)3;\n  a1->f_28 = (int)0x621bc597;\n  FUN_140001100(a2, undefined, a1 /* maybe */);\n  std::string s58;\n  std::string::string_copied(&s58, a2);\n  // on unwind, handler FUN_140001200\n  i64 v9 = write_decimal(s58.text, popcount64(a2));\n}\n',
    0x140001200: 'void FUN_140001200(void) {\n' + ''.join(f'  FUN_140001000({i});\n' for i in range(400)) + '}\n',
}
# The version before: at other addresses, with other numbers of variables, and with two changes.
OLD = {0x140000100: 'int FUN_140000100(int a1) {\n  int v4 = 0;\n  if (a1 > 2) v4 = FUN_140000900(a1, "too many cakes");\n  g_140004000 += v4;\n  puts("done");\n  return v4;\n}\n'}
TWIN = {0x140001000: 0x140000100}
ASM = {a: ''.join(f'0x{a + 4 * i:x} {t}\n' for i, t in enumerate(['SUB RSP,0x28', 'MOV RBX,RCX', 'CALL 0x140001100', 'ADD RSP,0x28', 'RET'])) for a in C}
TEXTS = {0x140004000: 'too many cakes', 0x140004020: 'the oven is off'}
# Started with ANEW=1 it is the same server after an update: it has other C, and knows what was written before.
MADE = '2' if os.environ.get('ANEW') else '1'
if MADE == '2': C = {a: t.replace('{\n', '{\n  // an exception from here on ends the program\n  int made_anew = 2;\n', 1) for a, t in C.items()}
lock = threading.Condition(); people = {'cyd@example.com/desk': (P, '0x140001100')}
log, names, seen = [], {}, set()
if MADE == '2':
    for l in open(sys.argv[2] + '.log'):
        r = json.loads(l); seen.add(int(r['address'], 16)); names[int(r['address'], 16)] = r['value']
        for o in log:
            if o['address'] == r['address']: o['counts'] = 'no'
        log.append(r)
def callers(a): return [b for b in C if b != a and f'FUN_{a:x}(' in C[b]]
def rows(d): return ''.join(json.dumps(x) + '\n' for x in [{'program': P}, *d])
def record(at, who, name, reason):
    for r in log:
        if r['address'] == at: r['counts'] = 'no'
    names[int(at, 16)] = name
    log.append({'id': f'{len(log) + 1:016x}', 'time': time.strftime('%Y-%m-%dT%H:%M:%S', time.gmtime()), 'address': at, 'kind': 'name', 'source': 'person', 'author': who, 'counts': 'yes', 'value': name, 'reason': reason})
    with open(sys.argv[2] + '.log', 'a') as f: f.write(json.dumps(log[-1]) + '\n')
    lock.notify_all()
class H(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    def log_message(self, *a): pass
    def say(self, body, code=200):
        b = body.encode(); self.send_response(code); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        u = urlsplit(self.path); q = {k: v[0] for k, v in parse_qs(u.query, keep_blank_values=True).items()}
        C_ = OLD if q.get('program') == 'older' else C
        at = int(q['at'].split(',')[0], 16) if 'at' in q else 0
        if u.path == '/health': self.say('ok\n')
        elif u.path == '/v1/app': self.say(json.dumps({'app': 999 if MADE == '2' else 1, 'where': 'https://server.example.com/app'}) + '\n')
        elif u.path == '/v1/programs':
            with lock: open(sys.argv[2] + '.starts', 'a').write('one more has come\n')
            self.say(''.join(json.dumps({'program': p, 'base': '0x140000000', 'functions': len(c), 'c': len(c), 'made_by': MADE, 'state': 'ready', 'sha256': p}) + '\n' for p, c in ((P, C), ('older', OLD))))
        elif u.path == '/v1/here': self.say(rows({'who': w, 'program': p, 'at': a} for w, (p, a) in people.items()))
        elif u.path == '/v1/same': self.say(rows([{'program': 'older', 'fate': 'same', 'address': f'0x{TWIN[at]:x}', 'score': '0.999', 'reasons': 'code,caller', 'size': 64} if at in TWIN else {'program': 'older', 'fate': 'gone'}]))
        elif u.path == '/v1/list' and q.get('what') == 'strings': self.say(f'# program={P} state={len(log) + 1} rows={len(TEXTS)} address refs text\n' + ''.join(f'0x{a:x}\t1\t{t}\n' for a, t in TEXTS.items()))
        elif u.path == '/v1/list':
            time.sleep(float(os.environ.get('SLOW', 0)))
            self.say(f'# program={P} state={len(log) + 1} rows={len(C_)} address size callers kind name\n' + ''.join(f'0x{a:x}\t64\t{len(callers(a))}\t{"given" if a in names else "-"}\t{names.get(a, "")}\n' for a in C_))
        elif u.path == '/v1/function' and 'marks' in q.get('parts', ''): self.say('gb: there is no part "marks"\n', 400)
        elif u.path == '/v1/function':
            out = []
            with lock: open(sys.argv[2] + '.asked', 'a').write(f'{MADE} {q["at"]}\n')
            for t in q['at'].split(','):
                a = int(t, 16)
                if a not in C_: out.append({'asked': t, 'error': 'nothing is known there'}); continue
                around = lambda l: {'total': len(l), 'rows': [{'address': f'0x{x:x}', 'sites': 1, 'first': f'0x{x + 8:x}'} for x in l]}
                out.append({'program': P, 'address': f'0x{a:x}', 'asked': t, 'size': 64, 'name': names.get(a), 'c': C_[a], 'engine': 'new', 'callers': around(callers(a)), 'callees': around([]), 'comments': [], 'suggested': [{'name': 'Oven::heat', 'program': 'older', 'address': '0x140000900', 'reasons': 'caller,place', 'score': 0.978}] if a == 0x140001200 and a not in names else [], 'offered': [{'kind': 'proto', 'text': 'int f(Oven *oven, int cakes)', 'program': 'older', 'address': '0x140000900', 'reasons': 'caller,place', 'score': 0.981}, {'kind': 'comment', 'text': 'Bakes all of them, one by one', 'program': 'older', 'address': '0x140000900', 'reasons': 'caller,place', 'score': 0.981}] if a == 0x140001200 else [], 'state': {'c': 'ok'}, 'stamp': '1'})
            self.say(''.join(json.dumps(x) + '\n' for x in out))
        elif u.path == '/v1/search':
            t = q['text'] if 'regex' in q else re.escape(q['text']); t = rf'\b(?:{t})\b' if 'word' in q else t
            with lock: open(sys.argv[2], 'a').write(f'{u.path} {json.dumps({"text": q["text"], "how": [w for w in ("regex", "case", "word") if w in q]})}\n')
            hits = [(a, n, l) for a in C for n, l in enumerate(C[a].splitlines(), 1) if re.search(t, l, 0 if 'case' in q else re.I)]; skip = int(q.get('skip', 0)); most = int(q.get('limit', 50)); some = hits[skip:skip + most]
            out = rows({'where': 'c', 'address': f'0x{a:x}', 'line': n, 'text': l.strip()} for a, n, l in some)
            if skip + most < len(hits): out += json.dumps({'more': True, 'shown': len(some), 'total': len(hits), 'next': f'--skip {skip + most}'}) + '\n'
            self.say(out)
        elif u.path == '/v1/types': self.say(rows([{'type': 'Oven', 'kind': 'struct', 'source': 'person'}]))
        elif u.path == '/v1/type': self.say(rows([{'type': 'Oven', 'text': 'struct Oven {\n    @0x0 int heat;\n    @0x8 Oven *next;\n};'}]))
        elif u.path == '/v1/class': self.say(rows([{'table': '0x140005100', 'offset': 0, 'slots': 2, 'class': 'Oven'}]))
        elif u.path == '/v1/changed': self.say(f'# program={P} from=older state=1 rows=2 kind address from-address size from-size lines score library name\nchanged\t0x140001000\t0x140000100\t64\t70\t2\t0.999\t0\t-\nnew\t0x140001200\t-\t64\t-\t-\t-\t0\t-\n')
        elif u.path == '/v1/vtable' and at not in (0x140005000, 0x140005100): self.say('gb: no table of functions is there\n', 404)
        elif u.path == '/v1/vtable': self.say(rows([{'slots': 2}, {'slot': 0, 'function': '0x140001100', 'size': 64, 'callers': 1}, {'slot': 1, 'function': '0x140001200', 'size': 64, 'callers': 0}]))
        elif u.path == '/v1/proto': self.say('gb: nobody has said what the function takes and gives\n', 404)
        elif u.path == '/v1/asm': self.say(f'== {P}\n' + ASM.get(at, ''))
        elif u.path == '/v1/refs': self.say(f'== {P}\n# from kind function\n' + ''.join(f'0x{b + 8:x} call 0x{b:x}\n' for b in callers(at)))
        elif u.path == '/v1/names': self.say(rows({'address': f'0x{a:x}', 'name': n} for a, n in names.items()))
        elif u.path == '/v1/vars': self.say(rows([{'name': 'a1', 'size': 4, 'place': 'param:0'}]))
        elif u.path == '/v1/history': self.say(rows(r for r in log if not at or r['address'] == f'0x{at:x}'))
        elif u.path == '/v1/news':
            self.send_response(200); self.send_header('Content-Type', 'text/event-stream'); self.send_header('Connection', 'close'); self.end_headers()
            n = len(log); said = f'event: hello\ndata: {json.dumps({"interface": 2, "last": n + 1, "programs": [P]})}\n\n'
            try:
                while True:
                    self.wfile.write(said.encode()); self.wfile.flush()
                    with lock:
                        if len(log) == n: lock.wait(10)
                        said = ''.join(f'id: {i + 2}\nevent: change\ndata: {json.dumps({"program": P, **log[i]})}\n\n' for i in range(n, len(log))) or ': still here\n\n'; n = len(log)
            except OSError: pass
        else: self.say('gb: there is no such question\n', 404)
    def body(self):
        if 'Content-Length' in self.headers: return self.rfile.read(int(self.headers['Content-Length']))
        out = b''
        while n := int(self.rfile.readline(), 16): out += self.rfile.read(n); self.rfile.readline()
        self.rfile.readline()
        return out
    def do_POST(self):
        b = json.loads(self.body())
        if self.path != '/v1/here':
          with open(sys.argv[2], 'a') as f: f.write(f'{self.path} {json.dumps(b)}\n')
        if self.path in ('/v1/proto', '/v1/comment'): self.say(rows([{'result': 'good', 'functions': 1}] if b.get('check') else [{'id': f'{99:016x}', 'time': '2026-01-01T00:00:00', 'address': b['at'], 'kind': self.path[4:], 'source': 'person', 'author': 'ann@example.com/desk', 'counts': 'yes', 'value': b['text'], 'reason': f'taken over from {b.get("take")}'}])); return
        if self.path not in ('/v1/name', '/v1/here'): self.say('gb: only names can be written here\n', 400); return
        if self.path == '/v1/here': self.say('{}\n'); return
        a = int(b['at'], 16); was = b.get('was', '-')
        with lock:
            if a == 0x140001100 and a not in seen: seen.add(a); record(b['at'], 'bob@example.com/desk', 'Oven::theirs', 'faster by a moment')
            now = names.get(a, '-')
            if was == now: record(b['at'], 'ann@example.com/desk', b['name'], b.get('reason', f'taken over from {b.get("take")}')); self.say(rows([log[-1]])); return
        self.say(f'gb: it is "{now}" by now, not "{was}". history {b["at"]} says who changed it\n', 409)
if __name__ == '__main__': ThreadingHTTPServer(('127.0.0.1', int(sys.argv[1])), H).serve_forever()
