"""Finite exact noisy quantum instrument: shared Kraus choice, recorded measurement, feed-forward.
Uses prior Q(sqrt2,i) local proof bridge; independent exact dense statevector ensemble oracle.
"""
import sys,json,itertools
from pathlib import Path
from fractions import Fraction as F
import sympy as sp
P=Path(__file__).parent
sys.path.insert(0,str(P.parents[1]/'bridge100000/integration'))
from radical_trace import certify_trace,verify_trace
from test_radical import gate,enc_sym,embed
def build(p,pauli='X',wrong_independent=False):
    n=2;v={};fs=[];w={}
    def new(tag):
        v[tag]=2;return tag
    def add(scope,values):fs.append({'scope':scope,'values':[enc_sym(x)for x in values]})
    for side in ('k','b'):
        for q in range(n):
            x=new(f'{side}{q}_0');w[side,q]=x;add([x],[sp.Integer(1),sp.Integer(0)])
    def append_gate(g,i,control=None,mixture=None):
        _,*qs=g
        for side in ('k','b'):
            before=[w[side,q]for q in qs];after=[new(f'{side}{q}_{i}')for q in qs]
            for q,x in zip(qs,after):w[side,q]=x
            U=gate(g);choices=[sp.eye(U.rows),U]if control else [U]
            if mixture:
                z=mixture[side];scope=[z]+after+before;choices=[sp.eye(U.rows),U]
            elif control:scope=[control]+after+before
            else:scope=after+before
            if side=='b':choices=[M.conjugate()for M in choices]
            add(scope,[M[a,b]for M in choices for a in range(M.rows)for b in range(M.cols)])
    append_gate(('H',0),1);append_gate(('CX',0,1),2);append_gate(('T',1),3)
    z=new('noise');add([z],[1-p,p]);zz=z
    if wrong_independent:zz=new('noise_b');add([zz],[1-p,p])
    append_gate((pauli,1),4,mixture={'k':z,'b':zz})
    o=new('outcome')
    for side in ('k','b'):add([o,w[side,0]],[int(a==b)for a in (0,1)for b in (0,1)])
    append_gate(('X',1),5,control=o);append_gate(('H',1),6)
    return {'field':'Q(sqrt2,i)','variables':v,'factors':fs,'keep':[o,w['k',0],w['k',1],w['b',0],w['b',1]]}
def oracle(p,pauli):
    n=2;x=sp.zeros(4,1);x[0]=1
    for g in [('H',0),('CX',0,1),('T',1)]:x=sp.simplify(embed(n,g)*x)
    out=[sp.zeros(4),sp.zeros(4)]
    for z,prob in [(0,1-p),(1,p)]:
        a=embed(n,(pauli,1))*x if z else x
        for o in (0,1):
            Pj=sp.diag(*[int((i>>1)==o)for i in range(4)]);b=Pj*a
            if o:b=embed(n,('X',1))*b
            b=sp.simplify(embed(n,('H',1))*b);out[o]+=prob*b*b.conjugate().T
    return [enc_sym(M[i,j])for M in out for i in range(4)for j in range(4)],sum(sp.trace(M)for M in out)
def main():
    rows=[];wrong=0
    for i in range(12):
        p=sp.Rational(i+1,20);pauli='X' if i%2==0 else 'Z';s=build(p,pauli);c=certify_trace(s);assert verify_trace(s,c)
        want,norm=oracle(p,pauli);assert c['output']['values']==want and sp.simplify(norm)==1
        z=certify_trace(build(p,pauli,True));bad=z['output']['values']!=want;wrong+=bad
        rows.append({'noise':pauli,'probability':str(p),'all_density_entries_exact':True,'trace_one':True,'independent_noise_choice_counterexample':bad,'local_peak':c['maximum_local_assignments'],'spec_sha256':c['spec_sha256']})
    out={'instrument_cases':len(rows),'all_exact_density_entries':32*len(rows),'wrong_independent_kraus_choice_witnesses':wrong,'rows':rows,'scope':'two-qubit finite stochastic Pauli instrument with exact projective measurement and feed-forward; not arbitrary noisy circuit or hardware validation'}
    (P/'density-receipt.json').write_text(json.dumps(out,indent=2)+'\n');print({k:v for k,v in out.items()if k!='rows'})
if __name__=='__main__':main()
