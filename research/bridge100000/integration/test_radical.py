"""Circuit validation against independent SymPy exact physical statevector evolution."""
import sys,json,random,itertools
from pathlib import Path
from fractions import Fraction as F
import sympy as sp
from radical_bridge import certify,verify,born,ob,digest
P=Path(__file__).parent
I=sp.I;S=sp.sqrt(2)
def enc_sym(z):
    z=sp.expand_complex(sp.simplify(z));a=sp.expand(sp.re(z));c=sp.expand(sp.im(z))
    return [str(a.coeff(S,0)),str(a.coeff(S,1)),str(c.coeff(S,0)),str(c.coeff(S,1))]
def gate(g):
    name,*qs=g;d=1<<len(qs)
    if name=='H':return sp.Matrix([[1,1],[1,-1]])/S
    if name=='T':return sp.diag(1,(1+I)/S)
    if name=='Tdg':return sp.diag(1,(1-I)/S)
    if name=='R':return sp.Matrix([[sp.Rational(3,5),-sp.Rational(4,5)],[sp.Rational(4,5),sp.Rational(3,5)]])
    U=sp.zeros(d)
    for j in range(d):
        o,p=j,1
        if name=='X':o=j^1
        elif name=='Z':p=(-1)**j
        elif name=='S':p=I**j
        elif name=='CX':o=j^int(j>=2)
        elif name=='CZ':p=(-1)**int(j==3)
        elif name=='SWAP':o=((j&1)<<1)|(j>>1)
        elif name=='CCX':o=j^int(j>=6)
        else:raise ValueError(name)
        U[o,j]=p
    return U
def embed(n,g):
    _,*qs=g;U=gate(g);d=1<<n;M=sp.zeros(d)
    for col in range(d):
        loc=sum(((col>>(n-1-q))&1)<<(len(qs)-1-i)for i,q in enumerate(qs))
        for out in range(1<<len(qs)):
            row=col
            for i,q in enumerate(qs):
                m=1<<(n-1-q);row=(row|m)if out>>(len(qs)-1-i)&1 else row&~m
            M[row,col]=U[out,loc]
    return M
def spec(n,gs,inp):
    v={};fs=[];w=[]
    for q,b in enumerate(inp):
        x=f'q{q}_0';v[x]=2;w.append(x);fs.append({'scope':[x],'values':[enc_sym(sp.Integer(int(b==j)))for j in range(2)]})
    for k,g in enumerate(gs):
        _,*qs=g;before=[w[q]for q in qs];after=[f'q{q}_{k+1}'for q in qs]
        for q,x in zip(qs,after):v[x]=2;w[q]=x
        U=gate(g);fs.append({'scope':after+before,'values':[enc_sym(U[i,j])for i in range(U.rows)for j in range(U.cols)]})
    return {'field':'Q(sqrt2,i)','variables':v,'factors':fs,'keep':w}
def main():
    rng=random.Random(301220);rows=[];radical_nonzero=0;bad=0;cases=[]
    # Distinct signed gate sequences and initial states, including odd H and T.
    seen=set()
    for i in range(36):
        n=1+i%3;gs=[('H',i%n),('T',(i+1)%n)]
        for j in range(1 if n==3 else 1+i%2):
            if n>1 and rng.randrange(2):gs.append((rng.choice(['CX','CZ','SWAP']),*rng.sample(range(n),2)))
            else:gs.append((rng.choice(['X','Z','S','T','Tdg','R','H']),rng.randrange(n)))
        if n==3 and i%2:gs[-1]=('CCX',0,1,2)
        inp=tuple(rng.randrange(2)for _ in range(n))
        key=str((n,gs,inp))
        if key in seen:gs.append(('Tdg',i%n));key=str((n,gs,inp))
        while key in seen:gs.append(('Z',i%n));key=str((n,gs,inp))
        seen.add(key);cases.append((n,gs,inp))
    for n,gs,inp in cases:
        s=spec(n,gs,inp);c=certify(s);assert verify(s,c) if len(rows)<8 else True
        v=sp.zeros(1<<n,1);v[sum(b<<(n-1-i)for i,b in enumerate(inp))]=1
        for g in gs:v=sp.simplify(embed(n,g)*v)
        expected=[enc_sym(a)for a in v];assert c['output']['values']==expected
        b=born(c['output']);assert b['total_before_normalization']==['1','0']
        exprob=[enc_sym(sp.simplify(a*sp.conjugate(a)))[:2]for a in v];assert b['values']==exprob
        radical_nonzero+=any(F(x[1]) or F(x[3]) for x in expected)
        if len(rows)<8:
            tam=copy.deepcopy(c);tam['output']['values'][0][0]='9';tam['certificate_sha256']=digest({k:v for k,v in tam.items()if k!='certificate_sha256'});assert not verify(s,tam);bad+=1
        print('case',len(rows),'n',n,'vars',len(s['variables']),flush=True);rows.append({'n':n,'gates':gs,'input':inp,'amplitude':expected,'born':b['values'],'certificate_sha256':c['spec_sha256']})
    out={'exact_circuit_cases':len(rows),'nonrational_radical_amplitude_cases':radical_nonzero,'tamper_refusals':bad,'all_exact_norm_one':True,'amplitude_entries':sum(len(z['amplitude'])for z in rows),'rows':rows}
    (P/'radical-receipt.json').write_text(json.dumps(out,indent=2)+'\n');print({k:v for k,v in out.items()if k!='rows'})
if __name__=='__main__':
    import copy
    main()
