"""Stronger direct semantic circuits for mathematical truth tables."""
import argparse,json,hashlib
from pathlib import Path
from collections import Counter
from constants_phase import and_compute,evaluate,cost,emit_arbitrary
from scientia_x.quantum_phase_synthesis import _monomials

def controlled_phase(n,positive,negative,c):
    controls=tuple(sorted(set(positive)|set(negative)))
    neg=tuple(('X',j) for j in negative)
    if len(controls)==1:return neg+(('P8',controls[0],c),)+neg[::-1]
    pre,a=and_compute(controls,n)
    return neg+pre+(('P8',a,c),)+pre[::-1]+neg[::-1]

def marked_phase(n,table):
    off=Counter(table).most_common(1)[0][0];g=[]
    for x,e in enumerate(table):
        c=(e-off)%8
        if not c:continue
        pos=tuple(j for j in range(n) if x>>j&1);neg=tuple(j for j in range(n) if not x>>j&1)
        g.extend(controlled_phase(n,pos,neg,c))
    return off,tuple(g)

def direct_family(n,fam):
    if fam=='population_parity':
        pre=tuple(('CX',j-1,j) for j in range(1,n))
        return 0,pre+(('P8',n-1,1),)+pre[::-1]
    if fam=='valuation_mod8':
        g=[]
        for j in range(n):
            if j%8:g.extend(controlled_phase(n,(j,),tuple(range(j)),j%8))
        if n%8:g.extend(controlled_phase(n,(),tuple(range(n)),n%8))
        return 0,tuple(g)
    return None

def run(receipt):
    rows=[]
    for f in receipt['rows']:
        if f['family'].startswith('actual'):continue
        n=f['n'];table=f['table'];p=_monomials(n,table)
        circuits=[('direct_ANF',p.get(0,0),emit_arbitrary(n,p)),('marked_basis',*marked_phase(n,table))]
        semantic=direct_family(n,f['family'])
        if semantic:circuits.append(('semantic',*semantic))
        results=[]
        for name,off,g in circuits:
            for x,e in enumerate(table):assert evaluate(g,x,off)==(x,e)
            results.append({'method':name,'cost':cost(n,g),'checked_basis':1<<n})
        old=min(results,key=lambda x:x['cost']['native_gates'])
        best=min(f['results'],key=lambda x:x['net_cost']['native_gates'])
        rows.append({'id':f['id'],'n':n,'family':f['family'],'direct_controls':results,'strong_direct_best':old,
                     'best_constant_chart':best['mode'],'best_constant_cost':best['net_cost']})
    return {'source_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'rows':rows}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('receipt',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
    a.output.write_text(json.dumps(run(json.loads(a.receipt.read_text())),indent=2)+'\n')
