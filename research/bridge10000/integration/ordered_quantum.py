"""Quantum operator order replay on the prior Q(i)-representable circuit fixture set."""
import sys,json
from pathlib import Path
import sympy as sp
P=Path(__file__).parent
sys.path[:0]=[str(P.parent/'engine'),str(P.parents[1]/'bridge1000/quantum-transfer')]
from ordered_bridge import certify,verify,Refused
from amplitude_replay import gate_factor,emit
from fractions import Fraction as F
prior=json.load(open(P.parents[1]/'bridge1000/quantum-transfer/amplitude-receipt.json'))
def embed(n,g):
    _,*qs=g;U=gate_factor(g);d=1<<n;v=sp.zeros(d)
    for col in range(d):
        loc=sum(((col>>(n-1-q))&1)<<(len(qs)-1-i)for i,q in enumerate(qs))
        for out in range(1<<len(qs)):
            row=col
            for i,q in enumerate(qs):
                m=1<<(n-1-q);row=(row|m)if out>>(len(qs)-1-i)&1 else (row&~m)
            v[row,col]=U[out,loc]
    return v
def spec(n,gs,reverse=True):
    d=1<<n;h=sum(g[0]=='H'for g in gs);assert h%2==0
    mats=[embed(n,g)for g in gs];mats=mats[::-1] if reverse else mats
    if h:mats.insert(0,sp.eye(d)*sp.Rational(1,2**(h//2)))
    return {'field':'Q(i)','dimension':d,'variables':{},'factors':[{'scope':[],'values':[[[emit(m[i,j])for j in range(d)]for i in range(d)]]}for m in mats],'keep':[]}
def main():
    rows=[];refused=0;wrong=0
    for row in prior['rows']:
        n,gs=row['n'],row['gates'];s=spec(n,gs)
        if n>2:
            try:certify(s);raise AssertionError('unsupported 8D operator unexpectedly admitted')
            except Refused:refused+=1;continue
        c=certify(s);assert verify(s,c)
        idx=sum(b<<(n-1-i)for i,b in enumerate(row['input']));col=[r[idx]for r in c['output']['values'][0]]
        assert col==row['amplitude']
        probs=[str(F(x)**2+F(y)**2)for x,y in col];assert probs==row['probabilities']
        bad=certify(spec(n,gs,False));badcol=[r[idx]for r in bad['output']['values'][0]]
        wrong+=badcol!=col
        rows.append({'circuit':row['name'],'input':row['input'],'exact_amplitude':True,'exact_probability':True,'wrong_chronological_order_changed':badcol!=col,'certificate_sha256':c['spec_sha256']})
    out={'prior_quantum_cases':len(prior['rows']),'admitted_operator_replays':len(rows),'dimension_limit_refusals':refused,'incorrect_order_counterexamples':wrong,'rows':rows,'scope':'existing archived independent physical statevector oracle; bounded 1–2 qubit Q(i) matrices, not arbitrary quantum simulation'}
    (P/'ordered-quantum-receipt.json').write_text(json.dumps(out,indent=2)+'\n');print({k:v for k,v in out.items()if k!='rows'})
if __name__=='__main__':main()
