import json,os,subprocess,sys
exe,tools,ghidra,out=sys.argv[1:]; pdb=exe[:-4]+'.pdb'; Q={}
for v in('uses','behind'):
    d=f'{out}/{v}'; os.makedirs(d,exist_ok=True); e={**os.environ,'GB_DIR':d,'GB_GHIDRA':ghidra}; b=[f'{tools}/gb-{v}','-p',exe]; m=['--pdb',pdb,'--engine','new']
    r=subprocess.run([*b,'all',*m],env=e,capture_output=True,stdin=subprocess.DEVNULL); print(v,[l for l in r.stdout.decode().split('\n') if 'refused' in l or 'broke' in l],r.stderr.decode()[-300:])
    r=subprocess.run([*b,'c','--all',*m,'--bare','--lines','0','--json'],env=e,capture_output=True,stdin=subprocess.DEVNULL); q={}
    for l in r.stdout.decode(errors='replace').split('\n'):
        if l:
            z=json.loads(l)
            if 'c' in z: q[z['address']]=z
    Q[v]=q
L=[k for k in Q['behind'] if Q['behind'][k].get('engine')!=Q['uses'].get(k,{}).get('engine')]
print(len(L),L[:20])
for k in sorted(L,key=lambda k:len(Q['uses'][k]['c']))[:3]: print('##',k,Q['uses'][k]['engine'],'->',Q['behind'][k]['engine']); print(Q['uses'][k]['c'][:2500])
