"""Discover hidden exact invariant metrics without providing metric tensors."""
from pathlib import Path
import argparse,json,random
from fractions import Fraction as F
from axiom_loop.geometry.invariants import infer,matmul,ident,transpose,invariance,rank
def conjugate(A,C,D):return matmul(C,matmul(A,D))
def scramble(n,rng):
    C=ident(n);D=ident(n)
    for _ in range(12):
        i,j=rng.sample(range(n),2);k=rng.choice((-2,-1,1,2))
        E=ident(n);E[i][j]=k;Ei=ident(n);Ei[i][j]=-k
        C=matmul(E,C);D=matmul(D,Ei)
    assert matmul(C,D)==ident(n)
    return C,D
def fixtures(seed):
    r=random.Random(seed);n=4
    # Euclidean: sign flips and coordinate swaps.
    eu=[]
    for i in range(n):
        A=ident(n);A[i][i]=-1;eu.append(A)
    for i in range(n-1):
        A=ident(n);A[i],A[i+1]=A[i+1],A[i];eu.append(A)
    # Signature (2,2): rotations within sign blocks and rational boosts across them.
    lor=[]
    for i in range(n):
        A=ident(n);A[i][i]=-1;lor.append(A)
    for i,j in [(0,2),(0,3),(1,2),(1,3)]:
        A=ident(n);A[i][i]=A[j][j]=F(5,3);A[i][j]=A[j][i]=F(4,3);lor.append(A)
    # Symplectic: upper/lower shears on [q0,q1,p0,p1].
    sym=[]
    for i,j in [(0,0),(1,1),(0,1)]:
        A=ident(n);A[i][2+j]=A[j][2+i]=1;sym.append(A)
        sym.append(transpose(A))
    variants=[('positive',eu),('indefinite',lor),('alternating',sym),('no_form',[[[2*int(i==j)for j in range(n)]for i in range(n)]]),('degenerate',[[[int(i==j)*(1 if i==0 else 2)for j in range(n)]for i in range(n)]])]
    for name,maps in variants:
        C,D=scramble(n,r);yield name,[conjugate(A,C,D)for A in maps]
def main(o):
    rows=[]
    for seed in range(o.seed,o.seed+o.cases):
        for name,maps in fixtures(seed):
            results={k:infer(maps,k,max_trials=128)for k in ('symmetric','alternating')}
            claims={k:v['nondegenerate']for k,v in results.items()}
            if name=='positive':
                assert claims['symmetric'] and results['symmetric']['signature'] in ((4,0,0),(0,4,0))
            elif name=='indefinite':assert claims['symmetric'] and results['symmetric']['signature']==(2,2,0)
            elif name=='alternating':assert claims['alternating']
            elif name in ('no_form','degenerate'):assert not any(claims.values())
            rows.append(dict(seed=seed,kind=name,results=results))
    def enc(x):return str(x)if isinstance(x,F)else TypeError()
    Path(o.output).write_text(json.dumps(rows,default=enc,indent=2)+'\n');print('exact hidden geometry controls',len(rows),'all accepted/rejected as expected')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('output');p.add_argument('--seed',type=int,default=530951);p.add_argument('--cases',type=int,default=16);main(p.parse_args())
