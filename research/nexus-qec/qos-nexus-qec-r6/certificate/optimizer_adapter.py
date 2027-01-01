"""Adapter for deterministic, already executed direct-memory certificates.
The expensive native proof is run once per actual config by native_bound.py.
Each optimizer seed independently revalidates the same exact proof receipt;
no duplicate Monte Carlo or fake new computation is claimed.
"""
from pathlib import Path
from fractions import Fraction
import hashlib,json,shutil
P=Path(__file__).resolve().parent
OLD=P.parents[1]/'qos-nexus-qec-r5/certificate'
SCOPE='Direct rotated memory, 10000000 logical memories, both destructive bases, d repeated extraction rounds, independent categorical p=1/1000 physical gate/idle/reset/readout, native RX/MRX assumption, specified projected integer weighted matching. Distance-dependent rounds/physical wires tracked as costs; no device claim.'
def h(p):
 with open(p,'rb') as f:
  s=hashlib.sha256()
  while block:=f.read(1<<20):s.update(block)
 return s.hexdigest()
def config(d,version):
 return {'schema':'direct-qec-candidate-v1','distance':d,'steps':128,'native_x':True,'tail':'all-frontier-R5' if version=='R5' else 'terminal-focused-128-R6','version':version,'bases':['x','z']}
def baseline_config():return config(41,'R5')
def canonical_config(x):
 if type(x) is not dict or x not in [config(41,'R5'),config(41,'R6'),config(51,'R6')]:raise ValueError('unsupported direct config')
 return x
def generate(round_index,incumbent_config):
 return [config(41,'R6'),config(51,'R6')] if round_index==0 else []
def paths(c,b):
 d=c['distance'];v=c['version']
 if v=='R5':return OLD/f'optimized-{b}{d}.json',OLD/f'optimized-graph-{b}{d}.json',OLD/'block_transfer.cpp'
 if d==41:return P/f'matched-{b}{d}.json',OLD/f'optimized-graph-{b}{d}.json',OLD/'block_transfer.cpp'
 return P/f'optimized-{b}{d}.json',P/f'optimized-graph-{b}{d}.json',P/'block_transfer.cpp'
def source_paths():
 s={P/'native_bound.py',P/'pair_projection.py',P/'block_transfer.cpp',P/'test_native_bound.py',P/'terminal_tail.py',OLD/'native_bound.py',OLD/'pair_projection.py',OLD/'block_transfer.cpp',OLD.parent/'extraction/schedule.py'}
 for c in [baseline_config(),config(41,'R6'),config(51,'R6')]:
  for b in 'xz':s.update(paths(c,b))
 return sorted(s)
def checked(c,b,rp,gp,src):
 r=json.loads(rp.read_text());g=json.loads(gp.read_text());d=c['distance']
 assert r['passed'] is True and r['basis']==b and r['distance']==d and r['steps']==128 and r['physical_qubits']==2*d*d-1
 assert r['optimized_native_X_reset_readout'] is True and r['native_source_sha256']==h(src)
 assert r['r1_circuit_sha256']==g['circuit_sha256'] and g['distance']==d and g['basis']==b
 assert (r.get('new_graph_sha256') or r.get('r2_graph_sha256'))==h(gp)
 assert r['extraction_schedule_source_sha256']==h(OLD.parent/'extraction/schedule.py')
 finite,tail=map(Fraction,[r['finite_upper'],r['tail_upper']]);upper=Fraction(r['per_memory_upper'])
 assert upper==min(Fraction(1),finite+tail)
 if c['version']=='R6':
  if d==41:
   assert r['source_sha256']==h(P/'terminal_tail.py') and r['r5_receipt_sha256']==h(OLD/f'optimized-{b}{d}.json')
  assert r['terminal_tail_steps']==128 and tail==min(Fraction(r['old_unfocused_tail_upper']),Fraction(r['terminal_focused_tail_upper']))
 return upper
def compute(c,output_dir,copy):
 c=canonical_config(c);out=Path(output_dir);out.mkdir(parents=True,exist_ok=True)
 risk=Fraction(0);art={}
 for b in 'xz':
  src_r,src_g,src_cpp=paths(c,b);r=out/f'{b}-certificate.json';g=out/f'{b}-graph.json'
  if copy:shutil.copyfile(src_r,r);shutil.copyfile(src_g,g)
  assert h(r)==h(src_r) and h(g)==h(src_g)
  risk+=checked(c,b,r,g,src_cpp)
  art[r.name]=h(r);art[g.name]=h(g)
 risk=min(Fraction(1),10_000_000*risk)
 return {'scope':SCOPE,'risk_upper':str(risk),'resources':{'logical_memories':10_000_000,'physical_wires':10_000_000*(2*c['distance']**2-1),'extraction_rounds':c['distance']},'artifacts':art,'deterministic_certificate':True}
def evaluate(config,seed,output_dir):
 return compute(config,output_dir,True)
def verify(config,seed,result,output_dir):
 try:return result==compute(config,output_dir,False)
 except (AssertionError,OSError,ValueError,KeyError):return False
