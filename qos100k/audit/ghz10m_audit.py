"""Independent 10M GHZ support replay and explicit literal-shot confidence.
Support sampler law is mathematically exact for this single state; it is
not equivalent to executing the generic literal circuit for 8192 shots.
"""
from pathlib import Path
import hashlib,json,time
import numpy as np
from verify import cp_result,require
P=Path(__file__).resolve().parent
S=P.parent/'stabilizer'/'large10m'

def validate_meta(r,basis,method):
 n=10_000_000;shots=64 if method=="literal-stim" else 8192
 require((r['qubits'],r['basis'],r['method'],r['shots'],r['seed'],r['measurement_count'],r['unitary_gate_count'],r['toffoli_count'])==
    (n,basis,method,shots,20261231,n,n*(2 if basis=='x'else 1),0),"10M receipt scope/gate/shot mismatch")
 require(r['literal_gates_executed']==(method=="literal-stim"),"incorrect method labeling")
 require(r['measurement_bytes_streamed']==shots*(n//8)and r['oracle']['shots']==shots,"incomplete measurement evidence")
 require(r['oracle']['violations']==0 and r['passed'] is True,"GHZ violation receipt")
 ci=cp_result(0,shots,2)
 require(abs(float(ci['cp_upper_fraction'])-r['upper_95_pair_decimal'])<1e-14 and ci['strictly_below_target']==r['target_0.05_percent_met'],"confidence claim mismatch")
 return ci

def support_replay(r,basis):
 ci=validate_meta(r,basis,"exact-ghz-support");n=r['qubits'];shots=r['shots'];batch=r['batch'];m=n//8
 rng=np.random.Generator(np.random.PCG64(r['seed']));h=hashlib.sha256()
 count=dict(shots=0,all_zero=0,all_one=0,first_bit_ones=0,last_bit_ones=0,total_ones=0,violations=0)
 # Independent distribution proof: H0 then spanning CX chain yields
 # (|0...0>+|1...1>)/sqrt2; H on all n gives uniform even parity support.
 empty=bytes(m);full=bytes([255])*m
 for start in range(0,shots,batch):
    k=min(batch,shots-start)
    if basis=='z':
      v=rng.integers(0,2,size=k,dtype=np.uint8)
      for q in v:h.update(full if q else empty)
      o=int(v.sum());count['all_zero']+=k-o;count['all_one']+=o;count['first_bit_ones']+=o;count['last_bit_ones']+=o;count['total_ones']+=n*o
    else:
      a=rng.integers(0,256,size=(k,m),dtype=np.uint8)
      a[:,-1]&=127
      # Compute parity via total bit count, not the producer's xor parity lookup.
      ones=np.bitwise_count(a).sum(axis=1,dtype=np.uint64)
      last=(ones&1).astype(np.uint8)
      a[:,-1]|=last<<7
      h.update(a.tobytes());ones+=last
      count['total_ones']+=int(ones.sum(dtype=np.uint64));count['all_zero']+=int((ones==0).sum());count['all_one']+=int((ones==n).sum());count['first_bit_ones']+=int((a[:,0]&1).sum());count['last_bit_ones']+=int(last.sum())
      count['violations']+=int((ones&1).sum())
    count['shots']+=k
 require(count==r['oracle']and h.hexdigest()==r['measurement_sha256'],"independent support actual transcript mismatch")
 return dict(basis=basis,method="exact-ghz-support",actual_transcript_bytes=shots*m,measurement_sha256=h.hexdigest(),all_counters_match=True,ideal_connected_width=n,confidence=ci,literal_gates_executed=False)

def literal_meta(r,basis):
 ci=validate_meta(r,basis,"literal-stim")
 # Receipt-level check only unless actual literal execution replayed.
 require(not ci['strictly_below_target'],"64 literal samples cannot meet strict target")
 return dict(basis=basis,method="literal-stim",actual_transcript_bytes_reported=r['measurement_bytes_streamed'],measurement_sha256=r['measurement_sha256'],confidence=ci,independent_counter_replay=False,literal_gates_executed=True)

def run():
 t=time.monotonic();support=[];literal=[]
 for b in 'zx':
    literal.append(literal_meta(json.loads((S/f'fast-literal-{b}.json').read_text()),b))
    support.append(support_replay(json.loads((S/f'support-{b}.json').read_text()),b));print(b,support[-1]['measurement_sha256'],flush=True)
 out=dict(passed=True,scope="independently regenerated actual 10M-width GHZ exact-support raw bytes; proof from connected GHZ state not generic literal execution; literal 64-shot archived receipts checked but do not meet <.05% bound",
    ideal_connected_width=10_000_000,support_rows=support,literal_receipt_rows=literal,support_bytes_replayed=sum(x['actual_transcript_bytes']for x in support),elapsed_ms=round((time.monotonic()-t)*1000))
 (P/'ghz10m-independent.json').write_text(json.dumps(out,indent=2));print(json.dumps(out),flush=True)
if __name__=="__main__":run()
