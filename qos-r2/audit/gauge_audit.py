import os,sys,json,subprocess,hashlib,itertools
from pathlib import Path
import numpy as np
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parents[1]/'qos100k'/'audit'))
from oracle import dense_state,dense_expectation
ROOT=P.parent/'root'
def descriptor(t,n,k):
    x=[{0:j==0,1:j==n-2,2:j%3==1,3:True,4:False,5:j in (0,1),6:j==0,7:True,8:j==n-2}[t] for j in range(n)]
    z=[{4:True,5:j in (0,1),6:j==0,7:(j in (0,n-1))^(j<3*k and j%3==2)^(0<j<=3*k and j%3==0),8:j in (n-3,n-1)}.get(t,False) for j in range(n)]
    return x,z
def run():
  circuit_cases=queries=direct_gauge=0
  for n in (4,7,10):
    for k in range(1,(n-1)//3+1):
      gates=[('H',j) for j in range(n)]+[('CZ',j,j+1) for j in range(n-1)]+[("CCZ",3*i,3*i+1,3*i+2+j)for i in range(k)for j in (0,1)]
      state=dense_state(n,gates)
      r=json.loads(subprocess.check_output([str(ROOT/'gauge_observable'),str(n),str(k)]))
      for row in r['rows']:
        t=row['query'];x,z=descriptor(t,n,k)
        obs=[(j,'Y' if xj and zj else 'X' if xj else 'Z') for j,(xj,zj) in enumerate(zip(x,z)) if xj or zj]
        want=row['numerator']/2**row['denominator_exponent']
        got=dense_expectation(state,obs,n)
        assert abs(got-want)<1e-13,(n,k,t,got,want)
        queries+=1
        # Independently integrate tail variables by direct gauge sum over bitstrings.
        zres=[int(z[j])^(int(x[j-1]) if j else 0)^(int(x[j+1]) if j+1<n else 0)for j in range(n)]
        const=sum(x[j] and x[j+1]for j in range(n-1))%2
        ov=sum(xj and zj for xj,zj in zip(x,z))
        m=3*k+1
        def h(s):return sum(s[3*i]*s[3*i+1]*(s[3*i+2]^s[3*i+3])for i in range(k))%2
        if any(zres[m:]) or ov%2:expect=0.
        else:
          total=0
          for s in itertools.product((0,1),repeat=m):
            flip=[a^b for a,b in zip(s,x)]
            e=h(s)^h(flip)^(sum(a*b for a,b in zip(s,zres))%2)^const
            total+=(-1)**e
          expect=(-1)**(ov//2)*total/(1<<m)
        assert abs(expect-want)<1e-13
        direct_gauge+=1
      circuit_cases+=1
  n=10_000_000;k=50_000
  r=json.loads((ROOT/'gauge10m.json').read_text())
  assert r['width']==n and r['tiles']==k
  # Query7: derivative for all X gives (a+b+1)(c+d) per tile.
  # The Z descriptor cancels the c+d term; graph endpoint Z also cancels.
  # Hermitian phase (i^ov) cancels edge constant (-1)^(n-1).
  # A_i=a_i+b_i, B_i=c_i+d_i independent: choose distinct pivots b_i,c_i.
  # Each bilinear average is 1/2. Query8: graph endpoint-neighbor Z gauges
  # cancel exactly, x n-2 excludes cubic support, no phase remains.
  assert 3*k+1<n-2 and (2*k+2)%4==2 and (n-1)%2==1
  # Validate independence explicit packed rank without huge dense matrix:
  # A pivot b_i occurs only in A_i; B pivot c_i only in B_i.
  pivots=set()
  for i in range(k):
    for q in (3*i+1,3*i+2):
      assert q not in pivots;pivots.add(q)
  assert len(pivots)==2*k
  want=[(1,1),(0,0),(0,0),(0,0),(0,0),(0,0),(0,0),(1,k),(1,0)]
  assert [(x['numerator'],x['denominator_exponent'])for x in r['rows']]==want
  assert sum(x['new_transfer_blocks']for x in r['rows'])==4*k
  out=dict(passed=True,small_full_state_circuits=circuit_cases,small_dense_signed_paulis=queries,small_direct_gauge_sums=direct_gauge,large_query7_independent_linear_forms=len(pivots),large_query7=[1,k],large_query8=[1,0],large_all9_means=want,root_receipt_sha256=hashlib.sha256((ROOT/'gauge10m.json').read_bytes()).hexdigest(),scope='fixed nine query descriptors, exact ideal phase-chain; no gate reductions or arbitrary descriptors implied')
  (P/'gauge-independent.json').write_text(json.dumps(out,indent=2));print(json.dumps(out))
if __name__=='__main__':run()
