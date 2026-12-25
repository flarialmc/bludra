"""sorts.py EXE TOOLS PDBTOOL GHIDRA OUT: the casts `*(raw64 *)&s48.x` that copy a whole structure, by whether both sides have its type."""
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

# Classes with a constructor, destructor or `=` of their own: the PDB lists the methods.
own=set()
import struct
def pdbfields(path):
    d=open(path,'rb').read(); bs,_,_,dn,_,mp=struct.unpack_from('<6I',d,32); up=lambda n:(n+bs-1)//bs
    D=b''.join(d[p*bs:p*bs+bs] for p in struct.unpack_from('<%dI'%up(dn),d,mp*bs))[:dn]; n=struct.unpack_from('<I',D)[0]; sz=struct.unpack_from('<%dI'%n,D,4); at=4+4*n; bl=[]
    for x in sz: k=0 if x==0xffffffff else up(x); bl.append(struct.unpack_from('<%dI'%k,D,at)); at+=4*k
    T=b''.join(d[p*bs:p*bs+bs] for p in bl[2])[:sz[2]]; hs,lo,hi=struct.unpack_from('<3I',T,4); R=[]; q=hs
    while q+4<=len(T) and len(R)<hi-lo: l=struct.unpack_from('<H',T,q)[0]; R.append((q+2,l)); q+=l+2
    for p,l in R:
        k=struct.unpack_from('<H',T,p)[0]
        if k not in(0x1504,0x1505): continue
        c,prop,fl=struct.unpack_from('<HHI',T,p+2)
        if prop&0x80: continue
        q=p+18; v=struct.unpack_from('<H',T,q)[0]; q+=2 if v<0x8000 else {0x8000:3,0x8001:4,0x8002:4,0x8003:6,0x8004:6}.get(v,10); n=T[q:T.index(b'\0',q)].decode(errors='replace')
        # bit 1: constructors or a destructor; 2: operators; 5: `=`
        yield n,bool(prop&2),bool(prop&0x20)
for n,c,o in pdbfields(pdb):
    if c or o:
        for z in (n,re.sub(r'^(?:\w+::|`[^`]*\'::)+','',n)): own.add(norm(z))
b=text('new'); C=collections.Counter(); X=collections.defaultdict(list); PT=re.compile(r'(?:^\s*|[(,] ?)(?:const )?([A-Za-z_][\w:]*(?:<[^;(){}]*>[\w:]*)?) \*(\w+)(?=[,;)=]| =)',re.M)
L=r'\*\((\w+) \*\)(?:(&\(?s[0-9a-f]+(?:_\d+)?(?:\.\w+|\[\w+\])*\)?)|(\w+)(?![\w\[(.-]))'; ST=re.compile(r'^\s*(?:if \([^\n]*\) )?'+L+' = '+L+r';$',re.M); ONE=re.compile(r'\*\((\w+) \*\)&\(?(s[0-9a-f]+(?:_\d+)?)\)?(?![.\[\w])')
def typ(D,Q,a,p):
    if p: return Q.get(p)
    m=re.match(r'&\(?(s[0-9a-f]+(?:_\d+)?)((?:\.\w+|\[\w+\])*)',a); T=D.get(m[1])
    for q in re.findall(r'\.(\w+)|\[(\w+)\]',m[2]):
        if T is None: return None
        if q[0]: r=S[norm(strip(T)[0])].get(q[0]); T=r[1] if r else None
        else: T=re.sub(r'\[\d+\]','',T,1) if '[' in T else None
    return T
for f,c in b.items():
    D={}; Q={}
    for m in DEC.finditer(c):
        for v in m[2].split(', '):
            n=re.match(r'(\*?)(\w+)',v); (Q if n[1] else D).setdefault(n[2],m[1])
    for m in PT.finditer(c[:c.find('{')]): Q.setdefault(m[2],m[1])
    for m in ST.finditer(c):
        t,s1=m[1],W.get(m[1]); x,y=typ(D,Q,m[2],m[3]),typ(D,Q,m[5],m[6])
        if not s1 or s1!=W.get(m[4]): continue
        whole=lambda T:T is not None and norm(strip(T)[0]) in S and strip(T)[1]==1 and not T.endswith('*') and of(T)==s1
        k='both whole and of one type' if whole(x) and whole(y) and x==y else 'both whole, two types' if whole(x) and whole(y) else 'the target whole, the source not' if whole(x) else 'the source whole, the target not' if whole(y) else 'neither'
        if k[:4]=='both' and 'one' in k: k+=', which has a constructor, destructor or = of its own' if norm(x) in own or norm(x.split('::')[-1]) in own else ', plain'
        if m[2]==m[5] and m[3]==m[6]: k='ITSELF: '+k
        C[k]+=1; X[k].append((f,m[0].strip()[:110],x,y))
print(name,'copies in one statement',sum(C.values())); [print('%7d  %s'%(n,k)) for k,n in C.most_common()]
random.seed(3)
for k in sorted(X): print('--',k,*random.sample(X[k],min(4,len(X[k]))),sep='\n   ')

for how in ('pdb','none'):
    q=b if how=='pdb' else None
    if q is None:
        d=f'{out}/w/{name}.none'; os.makedirs(d,exist_ok=True); e={**os.environ,'GB_DIR':d,'GB_GHIDRA':ghidra}; g=[f'{tools}/gb-new','-p',exe]; q={}
        subprocess.run([*g,'all','--pdb','-'],env=e,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,stdin=subprocess.DEVNULL)
        r=subprocess.Popen([*g,'c','--all','--pdb','-','--bare','--lines','0','--json'],env=e,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,stdin=subprocess.DEVNULL)
        for l in r.stdout:
            z=json.loads(l.decode(errors='replace'))
            if 'c' in z and z.get('engine')=='new': q[z['address']]=z['c']
    n=0; fs=set(); ex=[]
    for f,c in q.items():
        for m in re.finditer(r'^\s*(?:if \([^\n]*\) )?([^\n=;]+?) = ([^\n;]+);$',c,re.M):
            if m[1].strip()==m[2].strip(): n+=1; fs.add(f); ex.append((f,m[0].strip()[:90]))
    print('SELF',how,'statements',n,'functions',len(fs),'of',len(q)); random.seed(5); print(*random.sample(ex,min(5,len(ex))),sep='\n   ')
