import subprocess,sys,difflib,re
a,b=sys.argv[1:3]; paths=sys.argv[3:]
fs=subprocess.run(['git','diff','--name-only',a,b,'--',*paths],capture_output=True,text=True).stdout.split('\n')
for f in filter(None,fs):
    if not f.endswith('.md'): continue
    g=lambda r:subprocess.run(['git','show',f'{r}:{f}'],capture_output=True,text=True).stdout
    x,y=g(a),g(b); print('==',f, len(re.sub(r'\s','',y))-len(re.sub(r'\s','',x)))
    X,Y=x.split('\n'),y.split('\n')
    for t,i1,i2,j1,j2 in difflib.SequenceMatcher(None,X,Y,autojunk=False).get_opcodes():
        if t=='equal': continue
        p,q='\n'.join(X[i1:i2]),'\n'.join(Y[j1:j2])
        s=difflib.SequenceMatcher(None,p,q,autojunk=False); out=''
        for u,a1,a2,b1,b2 in s.get_opcodes():
            if u=='equal':
                z=p[a1:a2]; out+= z if len(z)<40 else z[:18]+'…'+z[-18:]
            else: out+= (f'[-{p[a1:a2]}-]' if a2>a1 else '')+(f'{{+{q[b1:b2]}+}}' if b2>b1 else '')
        print('  @',out[:1800])
