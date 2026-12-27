"""changed.py EXE TOOLS OLD NEW GHIDRA OUT PART/N [SEED [TOLD]]: every function whose C is another with TOOLS/gb-NEW than with TOOLS/gb-OLD is judged with TOOLS/anew-NEW, and what is not right also with TOOLS/anew-OLD.
TOLD: `pdb`, with the PDB beside EXE; `alone`, without. In both the engines have the types that are worked out for the whole program, as everybody gets them."""
import collections,concurrent.futures,json,os,re,subprocess,sys

MEMBER = re.compile(r'(?:->|\.)\s*([A-Za-z_]\w*)')
NON_CODE_MEMBER = re.compile(r"""
    (?P<comment>
        /\* [\s\S]*? (?: \*/ | \Z )
      | // (?: \\(?:\r\n?|\n) | \\(?![\r\n]) | [^\\\r\n] )*
    )
  | (?<!\w)(?:u8|[uUL])?R"(?P<delimiter>[^()\\\s]{0,16})\(
        [\s\S]*? (?: \)(?P=delimiter)" | \Z )
  | (?:(?<!\w)(?:u8|[uUL]))?
    (?:
        "(?: \\(?:\r\n|[\s\S]) | [^"\\\r\n] )*(?:"|\\)?
      | '(?: \\(?:\r\n|[\s\S]) | [^'\\\r\n] )*(?:'|\\)?
    )
  | (?<!\w)(?:[0-9]|\.[0-9])(?:[eEpP][+-]|[\w.]|'(?=\w))*
  | \.\.\.
""", re.X)


def member_tokens(code):
    # A comment can separate an access operator from its field. Literals
    # are tokens in their own right, so a match must not cross one.
    def mask(match):
        return ' ' if match.group('comment') is not None else ';'

    return MEMBER.findall(NON_CODE_MEMBER.sub(mask, code))


def test_member_tokens():
    assert member_tokens(
        'p->first; /* WARNING: Could not recover jumptable at 0x000180000000. Too many branches */\n'
        '// p->hidden \\\n still.hidden\n value./* between */second; p->third;'
    ) == ['first', 'second', 'third']
    assert member_tokens(r'''
        "fake->field and an escaped \" followed by .ignored"; '\'', '.x';
        u8"more.hidden"; LR"stop(fake " and ->hidden )wrong")stop";
        item.visible; ptr->visible;
    ''') == ['visible', 'visible']
    assert member_tokens("1.e+2; .25f; 0x1.fp-3; 1'000.0; 1. skipped; ... skipped; (item1).kept;") == ['kept']
    assert member_tokens('a.kept; /* unterminated\nb.hidden;') == ['kept']


if sys.argv[1:] == ['--test-members']:
    test_member_tokens()
    sys.exit(0)

exe,tools,old,new,ghidra,out,part=sys.argv[1:8]; seed=sys.argv[8] if len(sys.argv)>8 else '1'; alone=sys.argv[9:]==['alone']; name=os.path.basename(exe)[:-4]; pdb=exe[:-4]+'.pdb'; k,n=map(int,part.split('/')); J=os.cpu_count() or 4
os.makedirs(out,exist_ok=True); say=open(f'{out}/{name}.{k}.txt','w')
def p(*a): s=' '.join(map(str,a)); print(s,flush=True); say.write(s+'\n'); say.flush()
BROKE={}
def text(v):
    d=f'{out}/w/{v}'; os.makedirs(d,exist_ok=True); e={**os.environ,'GB_DIR':d,'GB_GHIDRA':ghidra}; b=[f'{tools}/gb-{v}','-p',exe]; m=['--pdb','-' if alone else pdb,'--engine','new']
    r=subprocess.run([*b,'all',*m],env=e,capture_output=True,stdin=subprocess.DEVNULL)
    if r.returncode: p('gb all',v,r.returncode,r.stderr.decode()[-300:])
    BROKE[v]=[l for l in r.stdout.decode(errors='replace').split('\n') if re.match(r'(new|old) engine broke',l)]
    for l in BROKE[v]: p(name,part,v+':',l[:300])
    with open(d+'/c','wb') as f: subprocess.run([*b,'c','--all',*m,'--bare','--lines','0','--json'],env=e,stdout=f,stderr=subprocess.DEVNULL,stdin=subprocess.DEVNULL)
    q={}
    for l in open(d+'/c',errors='replace'):
        z=json.loads(l)
        if 'c' in z: q[int(z['address'],16)]=(z['c'],z.get('engine'))
    return q
a,b=text(old),text(new)
REM=re.compile(r' /\* (?:one of|or with other types:) \d+[^*]*\*/|^// the same code is also[^\n]*\n',re.M); t=collections.Counter()
CAST=re.compile(r'(?<![\w)\]])\((?:(?:const|struct|enum|union|unsigned|signed) )*[A-Za-z_][\w:]*(?:<[^()]*?>[\w:]*)*(?: ?\*+)?(?: ?\*)*\)(?=[\w(&*~!"-])')
ch=sorted(f for f in b if f in a and a[f][0]!=b[f][0])
for f in ch:
    x,y=(collections.Counter(member_tokens(q[f][0])) for q in (a,b)); t['names gained']+=sum((y-x).values()); t['names lost']+=sum((x-y).values()); t['other engine']+=a[f][1]!=b[f][1]
    u,v=(len(CAST.findall(q[f][0])) for q in (a,b)); t['casts before']+=u; t['casts now']+=v
    u,v=(len(re.findall(r'[(,] ?undefined(?=[,)])',q[f][0])) for q in (a,b)); t['arguments undefined, more']+=max(v-u,0); t['arguments undefined, fewer']+=max(u-v,0)
    u,v=(q[f][0].count('not always set in the program either') for q in (a,b)); t['variables not always set, more']+=max(v-u,0); t['variables not always set, fewer']+=max(u-v,0)
# Both texts of some of them, spread over the program, for a reader.
json.dump({'%x'%f:[a[f][0],b[f][0]] for f in ch[k::n][::len(ch)//n//200+1]},open(f'{out}/{name}.{k}.changed','w'))
# A remark changes nothing that the judge could see.
do=[f for f in ch if REM.sub('',a[f][0])!=REM.sub('',b[f][0]) and b[f][1]=='new'][k::n]
p(name,part,'functions',len(b),'only in one',len(set(a)^set(b)),'changed',len(ch),'to judge here',len(do),dict(t))
# What the older engine makes now is not judged here, and is a loss all the same.
gone=[f for f in ch if a[f][1]=='new' and b[f][1]!='new']
if gone: p(name,part,'NO LONGER DONE by the new engine:',len(gone),*['%x'%(f&0xfffffff) for f in gone[:12]])
d=open(exe,'rb').read(); pe=int.from_bytes(d[60:64],'little'); base=int.from_bytes(d[pe+48:pe+56],'little')
def told(v):
    ix=f'{out}/w/{v}.ix'; open(f'{out}/w/log','w').write('know 1\n')
    return [f'types={ix}.book',*([f'log={out}/w/log',f'folder={out}/w/{v}'] if alone else ['pdb='+pdb])]
def ready(v):
    ix=f'{out}/w/{v}.ix'
    if os.path.exists(ix+'.book'): return ix
    subprocess.run([f'{tools}/anew-{v}',ghidra,exe,ix,'index'],stdout=subprocess.DEVNULL); subprocess.run([f'{tools}/anew-{v}',ghidra,exe,ix,'book','book='+ix+'.book'],stdout=subprocess.DEVNULL); return ix
# How many of these functions have other C from the judge's tool too: what it draws alike it cannot judge.
def differ(l):
    q=[]
    for v in (old,new):
        ix=ready(v); x=[subprocess.Popen([f'{tools}/anew-{v}',ghidra,exe,ix,'texts',*told(v),f'part={i}/{J}'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,env={**os.environ,'NAMES':'1','SWITCHES':'accepted'}) for i in range(J)]
        with concurrent.futures.ThreadPoolExecutor(J) as e: q.append(dict(z.split(' ',1) for t in e.map(lambda y:y.communicate()[0],x) for z in t.split('\n') if re.match(r'[0-9a-f]+ ',z)))
    x,y=q; k=['%x'%(f-base) for f in l]; return sum(1 for f in k if f in y and x.get(f)!=y[f]),sum(1 for f in y if x.get(f)!=y[f]),sum(1 for f in k if f in y)
def judge(v,l):
    ix=ready(v)
    q=[subprocess.Popen([f'{tools}/anew-{v}',ghidra,exe,ix,'prove',*told(v),'deep=10','seed='+seed,'show=9999','n=9999999','max=65536',f'part={i}/{J}',*['%x'%(f-base) for f in l]],stdout=open(f'{out}/w/{v}.{i}','wb'),stderr=subprocess.STDOUT) for i in range(J)]
    for x in q: x.wait()
    r=collections.defaultdict(set); T={}; done=0; ends=0; given=0; lost=[]
    for i in range(J):
        said=0
        for z in open(f'{out}/w/{v}.{i}',errors='replace'):
            m=re.match(r'([0-9a-f]+) (wrong|counted|undecided) (\S+)',z)
            if m: r[m[1]].add(m[2]+':'+m[3]); T[m[1]]=z.rstrip()[:260]
            m=re.match(r'functions (\d+), done (\d+)',z)
            if m: said=int(m[1]); done+=int(m[2]); ends+=1
            # The last line. An older judge has none, and says only the numbers above, behind its last function too.
            if z.startswith('END: '):
                m=re.fullmatch(r'END: given (\d+), judged (\d+), not judged (\d+)',z.strip())
                if not m or int(m[1])!=int(m[2])+int(m[3]): lost.append(z.strip())
                else: said=int(m[1])
        given+=said
    if ends!=J: p('the judge broke off in',J-ends,'of',J,'parts',open(f'{out}/w/{v}.0',errors='replace').read()[-400:])
    if given!=len(l) or lost: p('THE JUDGE WITH',v,'WAS GIVEN',len(l),'FUNCTIONS AND SPEAKS OF',given,*lost[:3])
    return r,T,done,ends==J and given==len(l) and not lost
bad=bool(gone) or len(BROKE[new])>len(BROKE[old])
if do:
    x,y,z=differ(do); p(name,part,"the judge's tool has other C for",x,'of',z,'to judge here, and for',y,'in the whole program;',len(do)-z,'are blocks of handlers, which are judged and not compared here')
    r,T,done,whole=judge(new,do); l=[int(x,16)+base for x in r]; o,_,_,before=judge(old,l) if l else (collections.defaultdict(set),0,0,1)
    fresh=[f for f in r if r[f]-o.get(f,set())]; w=[f for f in fresh if any(x.startswith('wrong') for x in r[f]-o.get(f,set()))]; bad=bad or len(w) or not whole or not before
    p(name,part,'judged',done,'of',len(do),*(['NOT JUDGED',len(do)-done] if done!=len(do) else []),'not right',len(r),'of them wrong',sum(any(x.startswith('wrong') for x in v) for v in r.values()),'| newly wrong',len(w),'| newly counted',len(fresh)-len(w),'| no longer',sum(1 for f in o if o[f]-r.get(f,set())))
    json.dump({f:[T[f],a[int(f,16)+base][0],b[int(f,16)+base][0]] for f in fresh},open(f'{out}/{name}.{k}.texts','w'))
    for f in w[:30]+[f for f in fresh if f not in w][:60]: p('  ',T[f])
sys.exit(1 if bad else 0)
