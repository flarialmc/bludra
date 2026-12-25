"""changed.py EXE TOOLS OLD NEW GHIDRA OUT PART/N [SEED]: every function whose C is another with TOOLS/gb-NEW than with TOOLS/gb-OLD, with the PDB beside EXE, is judged with TOOLS/anew-NEW, and what is not right also with TOOLS/anew-OLD."""
import collections,json,os,re,subprocess,sys
exe,tools,old,new,ghidra,out,part=sys.argv[1:8]; seed=sys.argv[8] if len(sys.argv)>8 else '1'; name=os.path.basename(exe)[:-4]; pdb=exe[:-4]+'.pdb'; k,n=map(int,part.split('/')); J=os.cpu_count() or 4
os.makedirs(out,exist_ok=True); say=open(f'{out}/{name}.{k}.txt','w')
def p(*a): s=' '.join(map(str,a)); print(s,flush=True); say.write(s+'\n'); say.flush()
BROKE={}
def text(v):
    d=f'{out}/w/{v}'; os.makedirs(d,exist_ok=True); e={**os.environ,'GB_DIR':d,'GB_GHIDRA':ghidra}; b=[f'{tools}/gb-{v}','-p',exe]; m=['--pdb',pdb,'--engine','new']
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
REM=re.compile(r' /\* (?:one of|or with other types:) \d+[^*]*\*/|^// the same code is also[^\n]*\n',re.M); M=re.compile(r'(?:->|\.)\s*([A-Za-z_]\w*)'); t=collections.Counter()
ch=sorted(f for f in b if f in a and a[f][0]!=b[f][0])
for f in ch:
    x,y=(collections.Counter(M.findall(q[f][0])) for q in (a,b)); t['names gained']+=sum((y-x).values()); t['names lost']+=sum((x-y).values()); t['other engine']+=a[f][1]!=b[f][1]
    u,v=(len(re.findall(r'[(,] ?undefined(?=[,)])',q[f][0])) for q in (a,b)); t['arguments undefined, more']+=max(v-u,0); t['arguments undefined, fewer']+=max(u-v,0)
    u,v=(q[f][0].count('not always set in the program either') for q in (a,b)); t['variables not always set, more']+=max(v-u,0); t['variables not always set, fewer']+=max(u-v,0)
# A remark changes nothing that the judge could see.
do=[f for f in ch if REM.sub('',a[f][0])!=REM.sub('',b[f][0]) and b[f][1]=='new'][k::n]
p(name,part,'functions',len(b),'only in one',len(set(a)^set(b)),'changed',len(ch),'to judge here',len(do),dict(t))
# What the older engine makes now is not judged here, and is a loss all the same.
gone=[f for f in ch if a[f][1]=='new' and b[f][1]!='new']
if gone: p(name,part,'NO LONGER DONE by the new engine:',len(gone),*['%x'%(f&0xfffffff) for f in gone[:12]])
d=open(exe,'rb').read(); pe=int.from_bytes(d[60:64],'little'); base=int.from_bytes(d[pe+48:pe+56],'little')
def judge(v,l):
    ix=f'{out}/w/{v}.ix'; subprocess.run([f'{tools}/anew-{v}',ghidra,exe,ix,'index'],stdout=subprocess.DEVNULL)
    q=[subprocess.Popen([f'{tools}/anew-{v}',ghidra,exe,ix,'prove','pdb='+pdb,'deep=10','seed='+seed,'show=9999','n=9999999','max=65536',f'part={i}/{J}',*['%x'%(f-base) for f in l]],stdout=open(f'{out}/w/{v}.{i}','wb'),stderr=subprocess.STDOUT) for i in range(J)]
    for x in q: x.wait()
    r=collections.defaultdict(set); T={}; done=0; ends=0
    for i in range(J):
        for z in open(f'{out}/w/{v}.{i}',errors='replace'):
            m=re.match(r'([0-9a-f]+) (wrong|counted|undecided) (\S+)',z)
            if m: r[m[1]].add(m[2]+':'+m[3]); T[m[1]]=z.rstrip()[:260]
            m=re.match(r'functions \d+, done (\d+)',z)
            if m: done+=int(m[1]); ends+=1
    if ends!=J: p('the judge broke off in',J-ends,'of',J,'parts',open(f'{out}/w/{v}.0',errors='replace').read()[-400:])
    return r,T,done,ends==J
bad=bool(gone) or len(BROKE[new])>len(BROKE[old])
if do:
    r,T,done,whole=judge(new,do); l=[int(x,16)+base for x in r]; o,_,_,_=judge(old,l) if l else (collections.defaultdict(set),0,0,1)
    fresh=[f for f in r if r[f]-o.get(f,set())]; w=[f for f in fresh if any(x.startswith('wrong') for x in r[f]-o.get(f,set()))]; bad=bad or len(w) or not whole
    p(name,part,'judged',done,'of',len(do),'not right',len(r),'of them wrong',sum(any(x.startswith('wrong') for x in v) for v in r.values()),'| newly wrong',len(w),'| newly counted',len(fresh)-len(w),'| no longer',sum(1 for f in o if o[f]-r.get(f,set())))
    json.dump({f:[T[f],a[int(f,16)+base][0],b[int(f,16)+base][0]] for f in fresh},open(f'{out}/{name}.{k}.texts','w'))
    for f in w[:30]+[f for f in fresh if f not in w][:60]: p('  ',T[f])
sys.exit(1 if bad else 0)
