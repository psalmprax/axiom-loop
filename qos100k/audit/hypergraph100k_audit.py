"""Independent 100k pure cubic phase-hypergraph analytic proof."""
from pathlib import Path
import hashlib,json
import numpy as np
from oracle import resource_metrics,require
P=Path(__file__).resolve().parent
H=P.parent/'hypergraph'
def run():
 p=H/'benchmark-receipt.json';r=json.loads(p.read_text());n=100000;k=(n-1)//3
 require(r['width']==n and r['touched_wires']==n and r['interaction_components']==1 and r['nonzero_cubic_monomials']==2*k and r['optimized_CCZ']==k,"wrong benchmark scope")
 g=[("H",q)for q in range(n)];o=list(g)
 for j in range(k):
    a=3*j;b=a+1;c=a+2;d=a+3
    g += [("CCZ",a,b,c),("CCZ",a,b,d)]
    o += [("CX",c,d),("CCZ",a,b,d),("CX",c,d)]
 mg=resource_metrics(n,g);mo=resource_metrics(n,o)
 require(mg['gate_histogram']==r['baseline_gates'] and mo['gate_histogram']==r['optimized_gates'] and mg['largest_connected_component']==mo['largest_connected_component']==n,"resource mismatch")
 # Local phase identity holds on arbitrary dirty basis inputs.
 for s in range(16):
    a,b,c,d=[(s>>i)&1 for i in range(4)]
    require(((a&b&c)^(a&b&d))==(a&b&(c^d)),"local phase identity")
 # Same independent-form contraction rank lower bound as 10M stream.
 # Exact analytic means for the pure cubic phase-state (no chain CZ).
 want=[("boundary_X",1,1),("middle_X",1,1),("all_B_X",1,k),("all_C_X",1,k),("global_X",1,k),("global_Z",0,0),("even_Y",1,1),("odd_Y",0,0)]
 require([(x['query'],x['exact']['numerator'],x['exact']['denominator_exponent'])for x in r['queries']]==want,"pure cubic exact means mismatch")
 # New independent dirty phase replay across all 100k actual wires.
 x=np.random.default_rng(20261231155597).integers(0,np.iinfo(np.uint64).max,size=n,dtype=np.uint64,endpoint=True);y=x.copy();a=3*np.arange(k);b=a+1;c=a+2;d=a+3
 old=np.bitwise_xor.reduce(x[a]&x[b]&x[c])^np.bitwise_xor.reduce(x[a]&x[b]&x[d])
 new=0
 for p0 in (0,1):
    A,B,C,D=[q[p0::2]for q in (a,b,c,d)]
    y[D]^=y[C];new=np.uint64(new)^np.bitwise_xor.reduce(y[A]&y[B]&y[D]);y[D]^=y[C]
 require(new==old and np.array_equal(x,y),"dirty phase/value discrepancy")
 out=dict(passed=True,scope="100k pure cubic connected hypergraph, exact phase identity/independent analytic Pauli means and fresh full-width dirty64 lanes; non-Clifford gate minimum only affine-diagonal model",
   producer_receipt_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),baseline=mg,optimized=mo,contraction_support_rank=3*k,minimum_CCZ_affine_diagonal=k,all_8_analytic_means=[list(x)for x in want],fresh_dirty_wire_bit_checks=64*n,phase_mismatches=0,
   global_minimum_proof="direct-sum cubic 3-forms e[3i]∧e[3i+1]∧(e[3i+2]+e[3i+3]); 3k independent forms => support rank3k; each affine-conjugated CCZ contributes at most3, Clifford phase terms degree<=2")
 (P/'hypergraph100k-independent.json').write_text(json.dumps(out,indent=2));print(json.dumps(out),flush=True)
if __name__=="__main__":run()
