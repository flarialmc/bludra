"""sorts.py EXE TOOLS PDBTOOL GHIDRA OUT: the casts `*(raw64 *)&s48.x` that gb-new has more than gb-old, by what lies there in the PDB."""
import collections,json,os,random,re,subprocess,sys
exe,tools,tool,ghidra,out=sys.argv[1:]; pdb=exe[:-4]+'.pdb'; name=os.path.basename(exe)[:-4]
def text(v):
    d=f'{out}/w/{name}.s{v}'; os.makedirs(d,exist_ok=True); e={**os.environ,'GB_DIR':d,'GB_GHIDRA':ghidra}; b=[f'{tools}/gb-{v}','-p',exe]; m=['--pdb',pdb,'--engine','new']; q={}
    subprocess.run([*b,'all',*m],env=e,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,stdin=subprocess.DEVNULL)
    r=subprocess.Popen([*b,'c','--all',*m,'--bare','--lines','0','--json'],env=e,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,stdin=subprocess.DEVNULL)
    for l in r.stdout:
        z=json.loads(l.decode(errors='replace'))
        if 'c' in z: q[z['address']]=z['c']
    return q
norm=lambda s:re.sub(r'\W','_',s); S=collections.defaultdict(dict); size={}
for l in subprocess.run([tool,'members',pdb,exe],capture_output=True).stdout.decode(errors='replace').split('\n'):
    w=l.split('\t')
    if len(w)<4 or not w[0]: continue
    if w[2]: S[norm(w[0])][norm(w[2])]=(int(w[1],16),w[3])
    else: size[norm(w[0])]=int(w[1],16)
B={'char':1,'schar':1,'uchar':1,'byte':1,'bool':1,'short':2,'ushort':2,'wchar_t':2,'int':4,'uint':4,'long':4,'ulong':4,'float':4,'double':8,'long64':8,'ulong64':8,'__int64':8,'longlong':8,'ulonglong':8}
def strip(t):
    k=1
    while (q:=re.search(r'\[(\d+)\]$',t)): k*=int(q[1]); t=t[:q.start()].strip()
    return t,k
def of(t):
    t,k=strip(t); return 8*k if t.endswith('*') else k*(B.get(t) or size.get(norm(t),0))
W={'char':1,'byte':1,'raw8':1,'i16':2,'u16':2,'raw16':2,'int':4,'uint':4,'raw32':4,'float':4,'i64':8,'u64':8,'raw64':8,'double':8,'ivec2':8,'vec2':8,'raw128':16,'i64vec2':16,'dvec2':16,'vec4':16,'ivec4':16,'i16vec8':16,'u8vec16':16,'raw256':32}
CAST=re.compile(r'\*\((\w+) \*\)&\(?(s[0-9a-f]+(?:_\d+)?)((?:\.\w+|\[\w+\])*)\)?( = )?'); DEC=re.compile(r'^\s+([A-Za-z_][\w:]*(?:<[^;=]*>[\w:]*)?) ((?:\*?\w+(?:\[\w+\])*, )*\*?\w+(?:\[\w+\])*)(?: = [^;]*)?;',re.M)
C=collections.Counter(); X=collections.defaultdict(list); a,b=text('old'),text('new')
for f in b:
    if f not in a or a[f]==b[f]: continue
    D={}
    for m in DEC.finditer(b[f]):
        for v in m[2].split(', '): D.setdefault(re.match(r'\*?(\w+)',v)[1],m[1])
    new=collections.Counter(m.groups() for m in CAST.finditer(b[f])); new.subtract(m.groups() for m in CAST.finditer(a[f]))
    for (t,v,p,w),n in new.items():
        if n<=0: continue
        s=W.get(t); T=D.get(v); row=False
        for q in re.findall(r'\.(\w+)|\[(\w+)\]',p):
            if T is None: break
            if q[0]: r=S[norm(strip(T)[0])].get(q[0]); T=r[1] if r else None
            else: T=re.sub(r'\[\d+\]','',T,1) if '[' in T else T; row=True
        if not s or T is None or T.startswith('raw') or not of(T): k='not known'
        else:
            z=of(T); st,cnt=strip(T); inner=not st.endswith('*') and norm(st) in S and st not in B
            if z==s and inner: k='B a whole structure that is a member' if p else 'B the whole variable, a small structure'
            elif z==s: k='D the whole member, of another kind'
            elif s>z: k='A several members at once'+(', the first a structure' if inner else '')
            elif inner: k='C the front of a structure that is a member' if p else 'A several members at once, or the first, from the start of the variable'
            elif cnt>1: k='E several elements of a row'
            else: k='F a part of a member'
        C[k+(' (write)' if w else ' (read)')]+=n; X[k].append((f,t,v+p,T))
print(name,sum(C.values())); [print('%7d  %s'%(n,k)) for k,n in C.most_common()]
random.seed(2)
for k in sorted(X): print('--',k,*random.sample(X[k],min(4,len(X[k]))),sep='\n   ')
