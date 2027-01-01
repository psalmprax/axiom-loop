import argparse,gzip,json,hashlib,time,random
from pathlib import Path
from benchmark import canonical,replay,oracle,count,used
from optimizer_v3 import optimize
D=Path(__file__).parent

def run(tag,out):
 primary=D.parent.parent/'qos100k'/'compiler'/'output';old=json.loads((primary/f'{tag}-receipt.json').read_text());v2=json.loads((primary/f'{tag}-v2-receipt.json').read_text());blocks=json.loads((primary/f'{tag}-blocks.json').read_text())
 with gzip.open(primary/f'{tag}-source.json.gz','rb')as f:raw=f.read()
 assert hashlib.sha256(raw).hexdigest()==old['artifacts']['source']['sha256_canonical'];src=json.loads(raw);del raw
 t=time.perf_counter_ns();r=optimize(src['qubits'],src['gates']);ns=time.perf_counter_ns()-t;g=r['gates'];proof=r['receipt'];assert count(g)['CCX']==old['exact_classical_reversible_Toffoli_lower_bound'] and len(g)<=v2['v2_ops']==proof['v2_operations'] and used(g)==src['qubits']==100000
 with gzip.open(primary/f'{tag}-optimized.json.gz','rb')as f:raw=f.read()
 assert hashlib.sha256(raw).hexdigest()==old['artifacts']['optimized']['sha256_canonical'];v1=json.loads(raw)['gates'];del raw
 tests=[]
 for x in old['literal_replay']:
  rng=random.Random(x['seed']);state=[rng.getrandbits(64)for _ in range(100000)];want=oracle(blocks,state);z=hashlib.sha256(b''.join(a.to_bytes(8,'little')for a in want)).hexdigest();assert z==x['output_sha256'];row={'seed':x['seed'],'output_sha256':z,'basis_lanes':64,'wire_bit_comparisons_per_arm':6400000}
  for name,gg in ([('v1',v1),('v3',g)]if not tests else [('v3',g),('v1',v1)]):
   t=time.perf_counter_ns();got=replay(100000,gg,state);elapsed=time.perf_counter_ns()-t;assert got==want;row[name]={'actual_literal_gates':len(gg),'time_ns':elapsed}
  tests.append(row)
 out.mkdir(exist_ok=True,parents=True);c={'version':'qos.circuit.v1','qubits':100000,'gates':g,'measure':[]};raw=canonical(c);p=out/f'{tag}-v3-optimized.json.gz'
 with gzip.GzipFile(filename='',mode='wb',fileobj=p.open('wb'),mtime=0)as z:z.write(raw)
 rec={'passed':True,'tag':tag,'qubits':100000,'used_wires':100000,'source_sha256':old['artifacts']['source']['sha256_canonical'],'v1_sha256':old['artifacts']['optimized']['sha256_canonical'],'v3_sha256':hashlib.sha256(raw).hexdigest(),'v1_T':old['candidate_T'],'v3_T':proof['candidate_counts']['CCX'],'v1_ops':old['candidate_operations'],'v3_ops':len(g),'v1_CX':old['candidate_operations']-old['candidate_T'],'v3_CX':proof['candidate_counts'].get('CX',0),'lower_bound':old['exact_classical_reversible_Toffoli_lower_bound'],'policy_counts':proof['policy_counts'],'compiler_time_ns':ns,'symbolic_identities':proof['symbolic_output_identities'],'actual_dirty_lanes_each':128,'actual_wire_bit_checks_each':12800000,'tests':tests,'compressed_bytes':p.stat().st_size,'v2_sha256':v2['v2_sha256'],'v2_T':v2['v2_T'],'v2_ops':v2['v2_ops'],'v2_CX':v2['v2_CX'],'v3_ops_saved_vs_v2':v2['v2_ops']-len(g),'scope':'same fixed source map, exact rank and lower bound retained; duplicate geometry and bounded sparse transvection portfolio + commutation cancellation; V2 floor retained; actual bitplane execution not arbitrary statevector'}
 (out/f'{tag}-v3-receipt.json').write_text(json.dumps(rec,indent=2));(out/f'{tag}-v3-proof.json').write_text(json.dumps(proof,indent=2));print(json.dumps({k:v for k,v in rec.items()if k!='tests'},indent=2),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('tag',choices=['primary','heldout']);p.add_argument('--out',type=Path,default=D/'output');a=p.parse_args();run(a.tag,a.out)
