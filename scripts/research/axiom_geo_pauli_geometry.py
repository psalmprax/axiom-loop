"""Infer alternating invariant forms from actual Clifford coordinate maps."""
from pathlib import Path
import argparse,json
from axiom_loop.geometry.invariants import infer,ident,invariance
def gen(n,op,a,b):
    A=ident(2*n)
    # Pauli vector ordered (X support, Z support), use binary conjugation maps.
    if op==33:A[b][a]^=1;A[n+a][n+b]^=1
    elif op==32:A[n+a][b]^=1;A[n+b][a]^=1
    elif op==34:
        A[a],A[b]=A[b],A[a];A[n+a],A[n+b]=A[n+b],A[n+a]
    else:raise ValueError("unsupported")
    return A
def main(inp,out):
    groups={};ops={}
    for l in Path(inp).read_text().splitlines():
        k,*a=l.split();a=list(map(int,a))
        if k=='GROUP':groups[a[0]]=a[1:];ops[a[0]]=[]
        elif k=='OP':ops[a[0]].append(a[1:])
    n=3;J=[[int((i+n)% (2*n)==j)for j in range(2*n)]for i in range(2*n)]
    rows=[]
    for i,qs in groups.items():
        # Include actual distinct generator types. Counts are metadata only.
        M=[gen(n,o,a,b)for o,a,b,ct in ops[i]]
        if not M:continue
        r=infer(M,'alternating',2,max_trials=10000)
        assert all(invariance(A,J,2)for A in M)
        assert r['nondegenerate']
        rows.append(dict(group=i,wires=qs,actual_generators=ops[i],geometry=r,unique_standard=(r['invariant_space_dimension']==1 and r['witness']==J),standard_independently_preserved=True))
    Path(out).write_text(json.dumps(rows,indent=2)+'\n');print('groups',len(rows),'unique',sum(x['unique_standard']for x in rows),'nondegenerate',sum(x['geometry']['nondegenerate']for x in rows))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input');p.add_argument('output');a=p.parse_args();main(a.input,a.output)
