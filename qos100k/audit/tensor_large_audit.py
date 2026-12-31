"""Independent analytical 100k non-Clifford benchmark audit.
Actual tensor backend executed the workload; we separately verify its
receipt using the declared phase polynomial and independent RNG model.
The single interference sample is not a statistical failure-rate panel.
"""
from pathlib import Path
import hashlib,json,random
from oracle import resource_metrics,require
P=Path(__file__).resolve().parent
T=P.parent/'tensor'
def dig(b):return hashlib.sha256(b).hexdigest()
def phase_independent(b):
 # Inverse of each disjoint CCX on the uniform-basis labels, then T phase
 # on original targets; chain CZ phase after all permutations.
 y=bytearray(b)
 for q in range(0,len(y)-2,3):y[q+2]^=y[q]&y[q+1]
 t=sum(y[2::3]);cz=sum(a*b0 for a,b0 in zip(b,b[1:]))
 return (t+4*cz)%8
# zeta_8^k exact representation (real rational, real sqrt2, imag rational, imag sqrt2)
PH=[(1,0,0,0),(0,1,0,1),(0,0,1,0),(0,-1,0,1),(-1,0,0,0),(0,-1,0,-1),(0,0,-1,0),(0,1,0,-1)]
def sign_surd(a,b):
 if not b:return (a>0)-(a<0)
 if not a:return (b>0)-(b<0)
 if (a>0)==(b>0):return 1 if a>0 else -1
 cmp=(a*a>2*b*b)-(a*a<2*b*b)
 return cmp if a>0 else -cmp
def draw_biased(rng,sign):
 # threshold (2+sign*sqrt(2))/4. Compare exact dyadic intervals.
 u=0
 for k in range(1,4097):
    u=2*u+rng.getrandbits(1);p=1<<k
    if sign_surd(2*p-4*(u+1),sign*p)>=0:return 0,k
    if sign_surd(2*p-4*u,sign*p)<=0:return 1,k
 raise ValueError("unexpected comparator bit cap")
def interference_sample(n,q,seed):
 require(q%3==2 and 0<q<n-1,"analytic local H case not covered")
 rng=random.Random(seed);y=bytearray(n);bits=0
 # Uniform marginal on all non-H sites. At q, future q+1 sums the cosine
 # term to zero. At q+1, conditional threshold is (2 +/- sqrt2)/4 with sign
 # determined by measured H output and previous neighbor.
 for i in range(n):
    if i==q+1:
      y[i],k=draw_biased(rng,1 if (y[q]^y[q-1])==0 else -1);bits+=k
    else:y[i]=rng.getrandbits(1);bits+=1
 return y,bits
def run():
 receipt=json.loads((T/'benchmark-100k.json').read_text());n=100000
 require(receipt['qubits']==n and receipt['passed'] is True,"tensor receipt width/status")
 gates=[["H",q]for q in range(n)]+[["T",q]for q in range(2,n,3)]+[["CCX",q,q+1,q+2]for q in range(0,n-2,3)]+[["CZ",q,q+1]for q in range(n-1)]
 met=resource_metrics(n,gates)
 require(met['touched_wires']==met['largest_connected_component']==n and met['gate_count']==receipt['actual_gates_total'] and met['gate_histogram']==receipt['gate_counts'],"compiler/tensor workload resource mismatch")
 require(met['static_ccx']==33333 and met['static_t_rotations']==33333 and receipt['non_clifford_gates']==66666,"tensor nonlinear resource mismatch")
 # Check all adjacent mixed phase differences; local support only. No
 # claim to evaluate all 2^100000 amplitude values.
 edge_counts={4:0,5:0}
 for q in range(n-1):
    # All other bits zero. Transported T term for control pair contributes 1; CZ chain edge contributes4.
    delta=4+(q%3==0 and q+2<n);edge_counts[delta]+=1
 require({str(k):v for k,v in edge_counts.items()}==receipt['connected_edge_diff_counts'] and receipt['connected_phase_graph_edges']==n-1 and receipt['entangled_contiguous_cuts']==n-1,"tensor connected phase witness mismatch")
 rr=random.Random(310736133)
 inputs=[('zero',bytearray(n)),('random',bytearray(rr.getrandbits(1)for _ in range(n))),('nontrivial_ccx',bytearray([1,1,0])+bytearray(n-3))]
 checks=[]
 for (name,b),row in zip(inputs,receipt['amplitude_checks']):
    e=phase_independent(b)
    require(row['name']==name and row['phase_mod8']==e and tuple(row['numerator'])==PH[e]and row['denominator_power_two']==n//2+(e%2),"tensor exact phase/amplitude receipt mismatch")
    checks.append(dict(name=name,phase_mod8=e))
 rr=random.Random(20261231154230);z=bytes(rr.getrandbits(1)for _ in range(n))
 require(receipt['measurement_sha256']==dig(z) and receipt['measurement_ones']==sum(z) and receipt['measurement_bits']==n,"tensor actual measurement transcript mismatch")
 q=receipt['interference_test']['local_H_wire'];v,bits=interference_sample(n,q,20261231154231)
 require(dig(v)==receipt['interference_test']['measurement_sha256'] and bits==receipt['interference_test']['metrics']['random_bits'],"independent interference transcript mismatch")
 require(receipt['interference_test']['metrics']['conditional_nonuniform']==1,"unexpected interference count")
 out=dict(passed=True,scope="actual connected 100k exact MPS phase circuit; independent all-edge phase witness, three exact amplitudes, exact seeded uniform measurement and independently analytically reconstructed nonuniform interference sample; no statistical general non-Clifford error-rate claim",
    backend_source_sha256=dig((T/'exact_mps.py').read_bytes()),benchmark_source_sha256=dig((T/'benchmark_100k.py').read_bytes()),receipt_sha256=dig((T/'benchmark-100k.json').read_bytes()),
    resources=met,entanglement_edge_counts=edge_counts,amplitude_checks=checks,uniform_transcript_sha256=dig(z),interference_transcript_sha256=dig(v),
    interference_local_H_wire=q,interference_biased_wire=q+1,interference_probability_rule="(2 ± sqrt(2))/4",interference_random_bits=bits,no_statistical_error_claim=True)
 (P/'tensor-large-independent.json').write_text(json.dumps(out,indent=2));print(json.dumps(out),flush=True)
if __name__=="__main__":run()
