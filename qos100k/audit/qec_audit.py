"""Independent receipt replay and exact CSS coset verification.

The surface decoder algorithm is the same pinned matching implementation,
not a new independent QEC theorem. Separate exact CSS perfect-recovery
probability certificates and physical data-noise sampling are independently
rebuilt from parity-check matrices and syndrome correction.
"""
from pathlib import Path
import math,hashlib,json,itertools
from fractions import Fraction
from collections import Counter
import numpy as np
from verify import cp_result,cp_upper,require
P=Path(__file__).resolve().parent
Q=P.parent/'qec'
def dig(b):return hashlib.sha256(b).hexdigest()

def surface_replay(receipt):
 import stim,pymatching
 require(receipt['versions']=={'stim':stim.__version__,'pymatching':pymatching.__version__},"QEC version mismatch")
 rows=receipt['circuit_rows'];plans=[(b,d,p)for b in 'xz'for d,p in [(3,.001),(5,.001),(7,.001),(7,.005)]]
 require(len(rows)==len(plans)==8,"wrong QEC confidence family")
 out=[]
 for j,(r,(basis,d,p)) in enumerate(zip(rows,plans)):
    require((r['basis'],r['distance'],r['rounds'],r['physical_parameter'],r['shots'],r['seed'])==(basis,d,d,p,200000,314159265+j),"wrong surface workload")
    circ=stim.Circuit.generated("surface_code:rotated_memory_"+basis,distance=d,rounds=d,
        after_clifford_depolarization=p,before_round_data_depolarization=p,before_measure_flip_probability=p,after_reset_flip_probability=p)
    dem=circ.detector_error_model(decompose_errors=True);decoder=pymatching.Matching.from_detector_error_model(dem)
    require(dig(str(circ).encode())==r['circuit_sha256'] and dig(str(dem).encode())==r['dem_sha256'],"QEC workload digest mismatch")
    require((len(circ.get_final_qubit_coordinates()),circ.num_qubits,circ.num_detectors,decoder.num_edges)==(r['physical_qubits_used'],r['allocated_index_range'],r['detectors'],r['dem_edges']),"QEC resource claim mismatch")
    sampler=circ.compile_detector_sampler(seed=r['seed']);fails=0;bad=0;det=0;raw=0;fd=hashlib.sha256();sd=hashlib.sha256()
    for _ in range(20):
        ds,o=sampler.sample(10000,separate_observables=True)
        pred=decoder.decode_batch(ds)
        fail=np.any(pred!=o,axis=1);fails+=int(fail.sum());bad+=int(np.any((1^pred)!=o,axis=1).sum());raw+=int(np.any(o,axis=1).sum());det+=int(np.any(ds,axis=1).sum())
        fd.update(np.packbits(fail,bitorder='little').tobytes());sd.update(np.packbits(ds,bitorder='little').tobytes())
    require((fails,bad,raw,det)==(r['failures'],r['force_wrong_failure'],r['uncorrected_failure'],r['nonzero_detector_shots']),"QEC deterministic replay differs")
    ci=cp_result(fails,200000,8);u=float(ci['cp_upper_fraction'])
    require(abs(u-r['simultaneous_95pct_one_sided_upper'])<=1e-12 and bool(ci['strictly_below_target'])==r['per_logical_lt_0_05_percent'],"QEC confidence claim mismatch")
    require(abs(min(1,100000*u)-r['100k_union_upper_from_sample'])<=1e-12,"QEC union bound mismatch")
    out.append(dict(basis=basis,distance=d,noise_parameter=str(p),circuit_sha256=r['circuit_sha256'],dem_sha256=r['dem_sha256'],replayed_exact=True,raw_failure_digest=fd.hexdigest(),detector_digest=sd.hexdigest(),
      confidence=ci,union_bound_100k=format(min(1,100000*u),".17g"),physical_qubits_used=r['physical_qubits_used']))
    print("surface",basis,d,p,fails,ci['cp_upper_fraction'],flush=True)
 return out

def css_table():
 # Binary Hamming parity check rows, columns 001 through 111 (lsb row first).
 # Enumerate physical X/Z components independently of source decoder code.
 H=np.array([[(j>>i)&1 for j in range(1,8)]for i in range(3)],dtype=np.uint8)
 es=np.array(list(itertools.product(range(4),repeat=7)),dtype=np.uint8)
 x=es&1;z=(es>>1)&1
 def correct(A):
    syn=(A@H.T)%2
    B=A.copy()
    for i,ui in enumerate(syn):
        if ui.any():
            hits=np.flatnonzero(np.all(H.T==ui,axis=1));require(len(hits)==1,"invalid syndrome table")
            B[i,hits[0]]^=1
    require(not np.any((B@H.T)%2),"correction leaves syndrome")
    return B.sum(axis=1)%2
 residual=correct(x)|(correct(z)<<1)
 counts=[Counter()for _ in range(4)]
 lut=np.empty(4**7,np.uint8)
 for e,y in zip(es,residual):
    idx=sum(int(v)<<(2*j)for j,v in enumerate(e))
    lut[idx]=y;counts[int(y)][tuple(int(np.count_nonzero(e==i))for i in range(4))]+=1
 require(sum(map(sum,[[*c.values()]for c in counts]))==4**7,"CSS census mismatch")
 require(np.count_nonzero(residual[(es!=0).sum(axis=1)<=1])==0,"single-error recovery failed")
 require(np.any(residual[(es!=0).sum(axis=1)==2]),"wrong two-error control")
 return lut,counts

def ceil_fraction(x,places=24):
 base=10**places;k=(x.numerator*base+x.denominator-1)//x.denominator
 return f"{k//base}.{k%base:0{places}d}"

def exact_css(cert,counts):
 out=[]
 require(cert['exact_error_patterns_per_level']==4**7 and cert['single_errors_corrected']==21,"bad CSS claim counts")
 for row,p in zip(cert['independent_block_composition'],[Fraction(1,1000),Fraction(1,100),Fraction(1,20)]):
    require(row['physical_depolarization']==str(p),"CSS noise parameter mismatch")
    probs=[1-p,p/3,p/3,p/3];stages=[]
    for level,s in enumerate(row['stages'],1):
        probs=[sum(Fraction(n)*math.prod(pr**k for pr,k in zip(probs,exp))for exp,n in c.items())for c in counts]
        require(sum(probs)==1,"CSS probabilities not normalized")
        q=sum(probs[1:]);bound=min(Fraction(1),100000*q)
        require(s['exact_probability_sha256']==dig(f"{q.numerator}/{q.denominator}".encode())and s['logical_any_pauli_upper']==ceil_fraction(q)and s['100k_joint_failure_union_upper']==ceil_fraction(bound),"CSS exact probability mismatch")
        require(s['physical_data_per_logical']==7**level and s['physical_data_for_100k_logical']==100000*7**level and s['joint_lt_0_05_percent']==(bound<Fraction(1,2000)),"CSS resource/threshold mismatch")
        stages.append(dict(level=level,logical_error_upper=ceil_fraction(q),union_100k_upper=ceil_fraction(bound),joint_below_target=bound<Fraction(1,2000),physical_data_wires_for_100k=100000*7**level))
    out.append(dict(p=str(p),stages=stages))
 return out

def fullwidth_replay(receipt,lut):
 rows=receipt['rows'];require(len(rows)==15,"wrong fullwidth family")
 results=[]
 # Use packed integer keys via matrix-vector dot, not the source loop.
 weights=(4**np.arange(7,dtype=np.uint16)).astype(np.uint16)
 def reduce(A):return lut[(A.astype(np.uint16)@weights)]
 for k,r in enumerate(rows):
    p=Fraction(r['physical_model_probability']);seed=(81200+k if k<12 else 84100+k-12)
    require((r['seed'],r['logical_blocks'],r['physical_draws'],p)==(seed,100000,4900000,Fraction(1,1000)if k<12 else Fraction(1,20)),"wrong fullwidth model workload")
    a=np.random.default_rng(seed).integers(0,p.denominator*3,size=(100000,7,7),dtype=np.uint16)
    pauli=np.where(a<p.numerator*3,a%3+1,0).astype(np.uint8)
    l1=reduce(pauli);l2=reduce(l1)
    want=(int(np.count_nonzero(pauli)),int(np.count_nonzero(l1)),int(np.count_nonzero(l2)),np.bincount(l2,minlength=4).tolist(),dig(pauli.tobytes()),dig(l2.tobytes()))
    got=(r['physical_nonzero'],r['level1_nonzero'],r['level2_nonzero'],r['level2_pauli_counts'],r['pauli_digest'],r['logical_digest'])
    require(want==got,"fullwidth actual seeded physical/logical replay mismatch")
    results.append(dict(seed=seed,p=str(p),physical_draws=4900000,logical_blocks=100000,logical_failures=want[2],physical_digest=want[4],logical_digest=want[5]))
 return results
if __name__=="__main__":
 r=json.loads((Q/'receipt.json').read_text());s=surface_replay(r);lut,c=css_table();z=exact_css(r['perfect_recovery_composition'],c);f=fullwidth_replay(json.loads((Q/'fullwidth_receipt.json').read_text()),lut)
 out=dict(passed=True,scope="surface circuit-level matching decoder replay (same pinned Stim/PyMatching) and independent exact Hamming parity-check CSS perfect-recovery model; no physical hardware or arbitrary noisy universal 100k computation",surface_rows=s,exact_css_rows=z,fullwidth_rows=f,physical_draws_replayed=sum(x['physical_draws']for x in f),logical_blocks_replayed=sum(x['logical_blocks']for x in f))
 (P/'qec-independent.json').write_text(json.dumps(out,indent=2));print("CSS & fullwidth independent",out['physical_draws_replayed'],out['logical_blocks_replayed'],flush=True)
