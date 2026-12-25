"""plain.py EXE TOOLS GHIDRA OUT: a program without a PDB, with TOOLS/gb-old and gb-new: what changes for whoever reads the C."""
import collections,json,os,random,re,subprocess,sys
exe,tools,ghidra,out=sys.argv[1:]; name=os.path.basename(exe)[:-4]; os.makedirs(out,exist_ok=True); P=exe[:-4]+'.pdb' if os.path.exists(exe[:-4]+'.pdb') else '-'
def text(v):
    d=f'{out}/w/{name}.{v}'; os.makedirs(d,exist_ok=True); e={**os.environ,'GB_DIR':d,'GB_GHIDRA':ghidra}; b=[f'{tools}/gb-{v}','-p',exe]
    subprocess.run([*b,'all','--pdb',P,'--engine','new'],env=e,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,stdin=subprocess.DEVNULL); q={}
    r=subprocess.Popen([*b,'c','--all','--pdb',P,'--engine','new','--bare','--lines','0','--json'],env=e,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,stdin=subprocess.DEVNULL)
    for l in r.stdout:
        z=json.loads(l.decode(errors='replace'))
        if 'c' in z: q[z['address']]=z['c']
    return q
a,b=text('old'),text('new'); ch=sorted(k for k in b if k in a and a[k]!=b[k])
K={'casts':re.compile(r'\((?:[\w:]+(?:<[^()]*?>)?(?: ?\*+)?)\)(?=[\w(&*~-])'),'casts to a pointer':re.compile(r'\((?:[\w:]+(?:<[^()]*?>)?) ?\*+\)'),'members of a structure in the frame':re.compile(r'\bs[0-9a-f]+\w*\.\w+'),'places of an array in the frame':re.compile(r'\bs[0-9a-f]+\w*\[\w+\]'),'raw numbers by address':re.compile(r'\*\(raw\d+ \*\)'),'structures declared in the frame':re.compile(r'^\s+S_\w+ s[0-9a-f]+',re.M),'lines':re.compile('\n')}
t={n:[sum(len(r.findall(q[k])) for k in ch) for q in (a,b)] for n,r in K.items()}
up=collections.Counter()
for k in ch:
    x,y=(len(K['casts'].findall(q[k])) for q in (a,b)); up['fewer casts' if y<x else 'more casts' if y>x else 'as many casts']+=1
print(name,'functions',len(b),'changed',len(ch),json.dumps(t),dict(up),flush=True)
M=re.compile(r'(?:->|\.)\s*([A-Za-z_]\w*)'); go=collections.Counter(); co=collections.Counter()
for k in ch:
    x,y=(collections.Counter(M.findall(q[k])) for q in (a,b)); go.update(x-y); co.update(y-x)
print('names gone',sum(go.values()),go.most_common(12),'names come',sum(co.values()),co.most_common(8))
random.seed(20); json.dump({'name':name,'functions':len(b),'changed':len(ch),'counts':t,'casts':up,'drawn':{k:[a[k],b[k]] for k in random.sample(ch,min(40,len(ch)))},'all':ch},open(f'{out}/{name}.json','w'))
more=[k for k in ch if len(K['casts'].findall(b[k]))>len(K['casts'].findall(a[k]))]
json.dump({k:[a[k],b[k]] for k in more[:60]},open(f'{out}/{name}.more.json','w'))
