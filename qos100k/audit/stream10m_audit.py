"""Independent 10M streaming phase-machine audit.
Large global observables solved analytically from GF(2) derivatives, not
the producer's transfer recurrence. Fresh full-width 64 dirty bitplanes
and actual small dense comparisons independently executed.
"""
from pathlib import Path
import hashlib,json,subprocess
import numpy as np
from oracle import dense_state,dense_expectation,require
P=Path(__file__).resolve().parent
S=P.parent/'stream10m'
def dig(b):return hashlib.sha256(b).hexdigest()
def expanded_hash(n,k):
 dt=np.dtype([('op','u1'),('a','<u4'),('b','<u4'),('c','<u4')],align=False)
 assert dt.itemsize==13
 h=hashlib.sha256()
 for op,N in [(1,n),(2,n-1)]:
    for s in range(0,N,100000):
       r=np.arange(s,min(s+100000,N),dtype=np.uint32);a=np.zeros(len(r),dtype=dt)
       a['op']=op;a['a']=r
       if op==2:a['b']=r+1
       h.update(a.tobytes())
 b=h.copy();o=h.copy()
 for s in range(0,k,100000):
    r=np.arange(s,min(s+100000,k),dtype=np.uint32)*3
    x=np.zeros(len(r)*2,dtype=dt)
    x['op']=3;x['a'][0::2]=r;x['a'][1::2]=r;x['b'][0::2]=r+1;x['b'][1::2]=r+1;x['c'][0::2]=r+2;x['c'][1::2]=r+3;b.update(x.tobytes())
    z=np.zeros(len(r)*3,dtype=dt);z['op'][0::3]=4;z['op'][1::3]=3;z['op'][2::3]=4
    z['a'][0::3]=r+2;z['a'][1::3]=r;z['a'][2::3]=r+2
    z['b'][0::3]=r+3;z['b'][1::3]=r+1;z['b'][2::3]=r+3;z['c'][1::3]=r+3;o.update(z.tobytes())
 return b.hexdigest(),o.hexdigest()

def analytic_large(n,k):
 # Valid for an even n=3m+1 with substantial uncubic tail.
 require(n%2==0 and (n-1)%3==0 and 3*k+6<n,"analytic tail assumptions not met")
 # Query 0: F derivative = x1(1+x2+x3); expectation 1/2.
 # 1: x[n-3]+x[n-1] balanced; 2: uncubic tail variable x[n-2] linear;
 # 3: tail endpoint x[n-1] linear; 4: all-Z parity uniform balanced.
 # 5: 1+x2+(x0+x1+1)(x2+x3), average over parity x0+x1
 # leaves x2=x3, then 1+x2 balanced; 6: independent x0 linear balanced.
 # 7: all-X derivative chain endpoint linears and cubic target linears
 # cancelled by Z mask. Constant (-1)^(n-1)=-1 canceled by Hermitian
 # Y factor i^(2k+2) when k even. Remaining sum_i A_i B_i where
 # A_i=x[3i]+x[3i+1], B_i=x[3i+2]+x[3i+3]. Independent 2k forms
 # due unique pivot coordinates x[3i+1], x[3i+2], hence mean 2^-k.
 # 8: tail graph stabilizer X[n-2]Z[n-3]Z[n-1], exact +1.
 sign=1 if k%2==0 else -1
 return [(1,1),(0,0),(0,0),(0,0),(0,0),(0,0),(0,0),(sign,k),(1,0)]

def dirty(n,k,seed):
 rng=np.random.default_rng(seed)
 v=rng.integers(0,np.iinfo(np.uint64).max,size=n,dtype=np.uint64,endpoint=True)
 w=v.copy()
 p=np.bitwise_xor.reduce(v[:-1]&v[1:])
 a=np.arange(k,dtype=np.int64)*3;b=a+1;c=a+2;d=a+3
 old=p^np.bitwise_xor.reduce(v[a]&v[b]&v[c])^np.bitwise_xor.reduce(v[a]&v[b]&v[d])
 new=p
 # Disjoint tile subfamilies only; restoration before other subfamily.
 for parity in [0,1]:
    A,B,C,D=[x[parity::2]for x in [a,b,c,d]]
    w[D]^=w[C];new^=np.bitwise_xor.reduce(w[A]&w[B]&w[D]);w[D]^=w[C]
 require(new==old and np.array_equal(v,w),"10M fresh dirty full-width mismatch")
 return dict(seed=seed,lanes=64,actual_wire_bit_checks=64*n,phase_mismatches=0,all_wire_values_restored=True,phase_digest=dig(old.tobytes()),basis_digest=dig(v.tobytes()))

def query(n,k,i):
 def x(j):
    return [j==0,j==n-2,j%3==1,True,False,j in(0,1),j==0,True,j==n-2][i]
 def z(j):
    if i==4:return True
    if i==5:return j in(0,1)
    if i==6:return j==0
    if i==7:return (j in(0,n-1))^(j<3*k and j%3==2)^(0<j<=3*k and j%3==0)
    if i==8:return j in(n-3,n-1)
    return False
 return [(j,"IXZY"[int(x(j))+2*int(z(j))])for j in range(n)if x(j)or z(j)]
def small_panel():
 rows=[]
 for n,k in [(4,1),(7,1),(7,2),(10,1),(10,2),(10,3)]:
    g=[["H",q]for q in range(n)]+[["CZ",q,q+1]for q in range(n-1)];o=list(g)
    for i in range(k):
       a=3*i;b=a+1;c=a+2;d=a+3
       g.extend([["CCZ",a,b,c],["CCZ",a,b,d]])
       o.extend([["CX",c,d],["CCZ",a,b,d],["CX",c,d]])
    v=dense_state(n,g);w=dense_state(n,o);err=float(np.max(np.abs(v-w)))
    require(err<2e-10,"dense 10M motif source/optimized disagreement")
    # Actual producer executable at independently selected small widths;
    # some queries may fall outside its assumed representable mean format.
    raw=subprocess.run([str(S/'stream'),str(n),str(k)],capture_output=True,check=True)
    receipt=json.loads(raw.stdout)
    errs=[]
    for i,r in enumerate(receipt["observables"]):
       p=query(n,k,i);a=dense_expectation(v,p,n);b=dense_expectation(w,p,n);q=r["numerator"]*2.0**(-r["denominator_exponent"])
       require(abs(a-q)<2e-10 and abs(b-q)<2e-10,"dense independent observable mismatch")
       errs.append(abs(a-q))
    rows.append(dict(width=n,tiles=k,full_state_amplitude_checks=1<<n,observables=len(errs),max_amplitude_error=format(err,".17g"),max_observable_error=format(max(errs),".17g")))
 return rows
def run():
 receipt=json.loads((S/'receipt-10m.json').read_text());n=10000000;k=50000
 require((receipt['width'],receipt['cubic_tiles'],receipt['connected_chain_edges'])==(n,k,n-1),"10M workload mismatch")
 h0,h1=expanded_hash(n,k)
 require((h0,h1)==(receipt['literal_gate_stream_baseline_sha256'],receipt['literal_gate_stream_optimized_sha256']),"expanded gate hash mismatch")
 require((n+n-1+2*k,n+n-1+3*k,2*k,k)==(receipt['baseline_total_gates'],receipt['optimized_total_gates'],receipt['baseline_CCZ'],receipt['optimized_CCZ']),"gate count mismatch")
 wants=analytic_large(n,k)
 require([(r["numerator"],r["denominator_exponent"])for r in receipt['observables']]==wants,"full 10M analytic Pauli mismatch")
 # Exhaustive exact local phase identity, independent of source transfer.
 for bits in range(16):
    a,b,c,d=[(bits>>j)&1 for j in range(4)]
    want=(a&b&c)^(a&b&d);v=d^c;got=a&b&v;v^=c
    require(got==want and v==d,"local 4-wire phase relation failed")
 out=dict(passed=True,scope="actual 10M-width connected phase-chain; independent expanded gate hash, fresh full-width dirty bitplanes, analytic GF(2) all nine global Pauli means, independent dense small circuits; not universal/noisy machine",
    source_sha256=dig((S/'stream.cpp').read_bytes()),producer_receipt_sha256=dig((S/'receipt-10m.json').read_bytes()),width=n,connected_edges=n-1,tiles=k,baseline_gate_hash=h0,optimized_gate_hash=h1,
    baseline_CCZ=2*k,optimized_CCZ=k,minimum_CCZ_affine_diagonal=k,cubic_contraction_support_rank=3*k,lower_bound_scope="top cubic ANF exterior form sum of k direct-sum wedges e[3i]∧e[3i+1]∧(e[3i+2]+e[3i+3]); all3k forms independent by unique pivots. Each CCZ in affine frame contributes at most3 support dimensions, Clifford phase degree<=2; minimum k in this restricted model, not unrestricted quantum",analytic_observables=[dict(query=i,numerator=p,denominator_exponent=e)for i,(p,e)in enumerate(wants)],
    global_query7_proof="linear terms cancel, independent 2k linear forms A_i,B_i yield normalized sum 2^-k; Hermitian Pauli sign cancels constant",
    fresh_dirty=dirty(n,k,20261231155599),small_dense=small_panel())
 (P/'stream10m-independent.json').write_text(json.dumps(out,indent=2));print(json.dumps(out),flush=True)
if __name__=="__main__":run()
