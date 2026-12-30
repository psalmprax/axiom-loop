"""Actual pinned AXIOM-GTC exact Tensor.contract vs ordered bridge."""
from pathlib import Path
import sys,json,random
from fractions import Fraction as F
P=Path(__file__).parent
sys.path[:0]=[str(P.parent/'engine'),str(P.parents[1]/'bridge1000/integration/sources')]
from ordered_bridge import certify,verify,Refused
from axiom_gtc.tensor import Tensor,contract
def matmul(a,b):
    n=len(a)
    out=contract(Tensor((n,n),[F(x)for r in a for x in r]),Tensor((n,n),[F(x)for r in b for x in r]),[1],[0])
    return [[out.data[i*n+j] for j in range(n)]for i in range(n)]
def enc(a):return [[str(F(x))for x in r]for r in a]
def main():
    rows=[];rng=random.Random(301215)
    for i in range(32):
        n=2+i%2;sz=2+i%3
        def rn():return [[F(rng.randrange(-4,5),rng.randrange(1,5))for _ in range(n)]for _ in range(n)]
        A=[rn()for _ in range(sz)];C=[rn()for _ in range(sz)]
        B=[[[F(v+1) if r==c else F(0)for c in range(n)]for r in range(n)]if i%2==0 else rn()for v in range(2)]
        s={'field':'Q','dimension':n,'variables':{'x':sz,'z':2},'factors':[{'scope':['x'],'values':[enc(a)for a in A]},{'scope':['z'],'values':[enc(b)for b in B]},{'scope':['x'],'values':[enc(c)for c in C]}],'keep':['z']}
        expected=[]
        for z in range(2):
            acc=[[F(0)]*n for _ in range(n)]
            for a,c in zip(A,C):
                r=matmul(matmul(a,B[z]),c)
                acc=[[x+y for x,y in zip(l,rr)]for l,rr in zip(acc,r)]
            expected.append(enc(acc))
        out=certify(s,strategy='auto');assert verify(s,out) and out['output']['values']==expected
        refused=False
        try: q=certify(s,strategy='commute');assert q['output']['values']==expected
        except Refused:refused=True
        assert refused==(i%2==1)
        rows.append({'spec_sha256':out['spec_sha256'],'exact_gtc_ordered_contraction':True,'unsafe_compact_refused':refused})
    (P/'ordered-gtc-receipt.json').write_text(json.dumps({'cases':len(rows),'refused_unsafe_compact':sum(r['unsafe_compact_refused']for r in rows),'rows':rows},indent=2)+'\n');print('32 actual pinned GTC exact contractions; 16 unsafe regroup refusals')
if __name__=='__main__':main()
