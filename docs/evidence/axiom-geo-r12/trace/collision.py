"""Information-loss witness for public P² numerator multiplier from actual native D,N."""
from pathlib import Path
import sys,json,collections
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'geo-r11/frozen/src/dqi_v8'))
import v8_model as V
M=V.M;P=Path(__file__).resolve().parent
raw=json.load(open(P/'prefix-semantic.json'))['results']
def rem(a,b):return M.trim(M.pdivmod(a,b)[1])
def add(a,b):return M.trim(M.padd(a,b))
def mul(a,b):return M.trim(M.pmul(a,b))
def mono(a):return M.trim(M.pscale(a,M.inv(a[-1])))if a else []
def gcd(a,b):
 while b:a,b=b,rem(a,b)
 return mono(a)
P2=[1]
for d in range(2048,2056):P2=mul(P2,mul([d,1,1],[d,1,1]))
rows=[]
for r in raw:
 D,N=r['observed_d'],r['observed_n'];res=[d for d in range(2048,2056)if not rem(D,[d,1,1])];g=gcd(D,P2);deg=len(g)-1;delta=None
 if deg:
  delta,left=M.pdivmod(D,g);assert not M.trim(left)and delta and len(delta)<len(D);assert not rem(mul(P2,delta),D);assert add(N,delta)!=N;assert rem(mul(P2,N),D)==rem(mul(P2,add(N,delta)),D)
 rows.append(dict(index=r['index'],weight=r['weight'],vanishing_places=res,gcd_degree=deg,kernel_bits=12*deg,nonzero_N=bool(N),collision_delta=delta))
print(collections.Counter((r['weight'],r['gcd_degree'],r['nonzero_N'])for r in rows if r['gcd_degree']));print('zero gcd count',sum(r['gcd_degree']==0 for r in rows));
(P/'collision-receipt.json').write_text(json.dumps(rows,indent=2))
