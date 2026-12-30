"""Resynthesize exact physical affine runs of public20 native circuit.
All HMR/classical/phase/CCX operations are barriers; rank is on all12
physical bits, never limited to sampled reachable values.
"""
import argparse,json,random
from pathlib import Path
from collections import Counter
from axiom_loop.geometry.frame_reentry import linear_reduce,_apply_rows,transpose
from axiom_loop.geometry.convergence import block_reduce,linear_portfolio
def cost(g):return sum(3 if x[0]==34 else 1 for x in g)
def matrix(lines,n=12):
    a=[1<<i for i in range(n)];c=0
    for op,*q in lines:
        if op==17:c^=1<<q[0]
        elif op==33:a[q[1]]^=a[q[0]];c^=((c>>q[0])&1)<<q[1]
        elif op==34:
            i,j=q;a[i],a[j]=a[j],a[i]
            if ((c>>i)^(c>>j))&1:c^=(1<<i)|(1<<j)
        else:raise ValueError(op)
    return tuple(a),c
def emit(g):
    return [f'X q{x[1]}' if x[0]==17 else f'{"CX"if x[0]==33 else "SWAP"} q{x[1]} q{x[2]}'for x in g]
def portfolio(A,c,seed):
    n=len(A);ident=[1<<i for i in range(n)]
    variants=[list(linear_portfolio(A))]
    for j in range(8):
        variants.append(list(reversed(linear_reduce(A,seed=seed+j,variants=8))))
    for block in (2,3,4,5):
        for sparse in (False,True):
            for flip in(False,True):
                g=block_reduce(transpose(A)if flip else A,block,sparse=sparse)
                if flip:g=[(op,b,a)for op,a,b in reversed(g)]
                assert _apply_rows(A,g)==ident
                variants.append(list(reversed(g)))
    suffix=[(17,i)for i in range(n)if c>>i&1]
    out=min((g+suffix for g in variants),key=lambda x:(cost(x),len(x)))
    assert matrix(out,n)==(A,c)
    return out
def run(text):
    out=[];cur=[];runs=[]
    def flush():
        if not cur:return
        A,c=matrix(cur);old=cur[:];new=portfolio(A,c,10201+len(runs))if len(cur)>=3 else old
        if (cost(new),len(new))>(cost(old),len(old)):new=old
        assert matrix(new)==matrix(old)
        out.extend(emit(new));runs.append(dict(old=len(old),new=len(new),old_cost=cost(old),new_cost=cost(new)))
        cur.clear()
    for line in text.splitlines():
        p=line.split()
        if p[0]in('CX','SWAP','X')and all(x.startswith('q')for x in p[1:]):
            cur.append(({'X':17,'CX':33,'SWAP':34}[p[0]],*(int(q[1:])for q in p[1:])))
        else:flush();out.append(line)
    flush();return '\n'.join(out)+'\n',dict(runs=runs,old_cost=sum(r['old_cost']for r in runs),new_cost=sum(r['new_cost']for r in runs))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('out',type=Path)
    a=p.parse_args();t,d=run(a.source.read_text());a.out.write_text(t);a.out.with_suffix('.json').write_text(json.dumps(d,indent=2)+'\n');print({k:v for k,v in d.items()if k!='runs'},len(d['runs']))
