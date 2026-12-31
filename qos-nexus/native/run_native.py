"""Campaign-bound exact native CX/CCX dirty-bitplane replay on all 10M offsets."""
from __future__ import annotations
import argparse,gzip,hashlib,json,os,platform,struct,subprocess,tempfile,time
from pathlib import Path
P=Path(__file__).resolve().parent
ROOT=P.parents[1]
CAMPAIGN_ID='dea7b8386f11fca637b6f82559c279273157a7432e8396e21fb9b89d354c68c8'
BASE={
 'primary':('8a19c3cd46c85f6ad3a26ea479170bfa5b0daf7a543404ca2a8c8ee579fb45ca','14a884b23818183061d99f30d22d3e71dde201a1a3ff3d6ae5be82d60e0f1b65','3f91395cc005951858e735910b74b216c53b236cd2a57592d28a485ac4dbef66'),
 'heldout':('89a8e326f0a65ba48bb3663d3013880a757924a1067cea96361fa202e9d4cbc0','11aff39b492cd183e32b704aa99e9f4f73455a387c917c180c26ad64d8b2c33c','3a148c4a4f5dd66b63ba56fbb53a20743937262051d10a74ded3364e7eec1d0f')}
def file_sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(1<<20),b''):h.update(b)
 return h.hexdigest()
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
def read_json(p):
 p=Path(p)
 with (gzip.open(p,'rt') if p.suffix=='.gz' else p.open()) as f:return json.load(f)
def require(cond,msg):
 if not cond:raise ValueError(msg)
def write_gate_tape(path,source,expected):
 raw=Path(source).read_bytes();raw_sha=hashlib.sha256(raw).hexdigest()
 d=json.loads(gzip.decompress(raw) if Path(source).suffix=='.gz' else raw)
 require(digest(d)==expected,'candidate canonical digest mismatch')
 require(type(d) is dict and set(d)=={'version','qubits','gates','measure'} and d['version']=='qos.circuit.v1' and type(d['qubits']) is int and d['qubits']==100000 and d['measure']==[],'unsupported native arithmetic IR')
 g=d['gates'];require(type(g) is list and len(g)<=3000000,'bad gate cap')
 ccx=0
 with Path(path).open('wb') as f:
  f.write(struct.pack('<II',100000,len(g)))
  for v in g:
   require(type(v) is list and len(v) in (3,4) and v[0] in ('CX','CCX') and len(v)==(3 if v[0]=='CX' else 4),'unsupported literal gate')
   q=v[1:];require(all(type(x) is int and 0<=x<100000 for x in q) and len(set(q))==len(q),'invalid gate wires')
   if v[0]=='CX':f.write(struct.pack('<IIII',0,*q,0))
   else:f.write(struct.pack('<IIII',1,*q));ccx+=1
 return {'sha256':expected,'file_sha256':raw_sha,'gates':len(g),'ccx':ccx,'tape_sha256':file_sha(path)}
def write_oracle(path,source,expected):
 raw=Path(source).read_bytes();require(hashlib.sha256(raw).hexdigest()==expected,'original oracle hash mismatch')
 blocks=json.loads(raw)
 require(type(blocks) is list,'bad block list')
 seen=set();rows=[];monomials=0
 for b in blocks:
  control=b['control'];inp=b['inputs'];out=b['outputs'];r=b['rows'];w=[control,*inp,*out]
  require(all(type(x) is int and 0<=x<100000 for x in w) and len(set(w))==len(w) and not seen.intersection(w),'oracle requires disjoint blocks')
  require(type(r) is list and len(r)==len(out),'oracle row mismatch')
  seen.update(w)
  for y,x in zip(out,r):
   require(type(x) is int and 0<=x<1<<len(inp),'bad oracle row')
   ix=[v for j,v in enumerate(inp) if x>>j&1];rows.append((control,y,ix));monomials+=len(ix)
 require(len(seen)==100000,'oracle must cover complete template width')
 with Path(path).open('wb') as f:
  f.write(struct.pack('<II',100000,len(rows)))
  for control,y,ix in rows:f.write(struct.pack('<III',control,y,len(ix))+struct.pack('<'+'I'*len(ix),*ix))
 return {'source_sha256':expected,'blocks':len(blocks),'rows':len(rows),'monomials':monomials,'tape_sha256':file_sha(path)}
def run(out,root=ROOT,campaign=None,candidates=None,expected=None,rounds=6,seed=20270101170153,tiles=100,candidate_workers=4):
 root=Path(root);campaign=Path(campaign or root/'qos-nexus/campaign.json')
 c=read_json(campaign)
 require(c['problem_id']==CAMPAIGN_ID and digest(c['problem'])==CAMPAIGN_ID,'wrong campaign problem')
 r4=root/'qos-r4/engine/results/10m-integrated.json';arith=c['problem']['inputs']['workloads']['arith']
 require(file_sha(r4)==arith['artifact_sha256'],'R4 baseline receipt hash mismatch')
 require(arith['templates']==sorted(v[1] for v in BASE.values()),'R4 template pins mismatch')
 require(type(rounds) is int and 1<=rounds<=16 and type(seed) is int and 0<=seed<2**64 and type(tiles) is int and 1<=tiles<=100 and type(candidate_workers) is int and 2<=candidate_workers<=8,'bad native budget')
 require((candidates is None)==(expected is None),'explicit candidate hashes required')
 if candidates is not None:require(len(candidates)==len(expected)==2,'primary/heldout pair required')
 start=time.perf_counter_ns();sources={p.name:file_sha(p) for p in (P/'run_native.py',P/'native_replay.cpp')}
 with tempfile.TemporaryDirectory() as tmp:
  w=Path(tmp);base_paths=[];cand_paths=[];row_paths=[];pin={}
  for k,tag in enumerate(BASE):
   compressed,canonical,oracle=BASE[tag]
   src=root/'qos-r2/compiler/output'/f'{tag}-v3-optimized.json.gz';blocks=root/'qos100k/compiler/output'/f'{tag}-blocks.json'
   require(file_sha(src)==compressed,'R4 compressed template mismatch')
   b=w/(tag+'-base.bin');pin[tag]={'baseline':write_gate_tape(b,src,canonical)}
   base_paths.append(b)
   if candidates is None:
    pin[tag]['candidate']=pin[tag]['baseline'];cand_paths.append(b)
   else:
    dst=w/(tag+'-cand.bin');pin[tag]['candidate']=write_gate_tape(dst,candidates[k],expected[k]);cand_paths.append(dst)
   o=w/(tag+'-rows.bin');pin[tag]['oracle']=write_oracle(o,blocks,oracle);row_paths.append(o)
  exe=w/'replay';src_copy=w/'native_replay.cpp';src_copy.write_bytes((P/'native_replay.cpp').read_bytes())
  require(file_sha(src_copy)==sources['native_replay.cpp'],'source changed before compile')
  subprocess.run(['g++','-O3','-std=c++17','-pthread',str(src_copy),'-lcrypto','-o',str(exe)],check=True)
  args=[str(exe),*map(str,base_paths+cand_paths+row_paths),str(tiles),str(rounds),str(seed),str(candidate_workers)]
  r=json.loads(subprocess.check_output([*args,'0']))
  negative_args=[*args[:-4],str(min(2,tiles)),'1',str(seed^0x123456),str(candidate_workers),'1']
  bad=json.loads(subprocess.check_output(negative_args))
  require(r['passed'] and bad['passed'] and bad['corruption_detected'] and r['mismatches']==0,'native validation failed')
  require(r['qubits']==tiles*100000 and r['dirty_bit_comparisons_per_arm']==tiles*100000*(rounds+2)*64,'native comparison coverage mismatch')
  for arm in r['arms']:
   key=arm['tag'].split('-')[0]
   counts=[pin[tag][key] for tag in BASE];g=sum(counts[i%2]['gates'] for i in range(tiles));t=sum(counts[i%2]['ccx'] for i in range(tiles))
   require((arm['gates'],arm['ccx'])==(g,t) and arm['output_sha256']==r['oracle_sha256'],'native arm metric mismatch')
  b=r['arms'][0];a=r['arms'][2]
  # CPU execution is independently timed, not part of proof of arithmetic.
  # Native sample equivalence alone cannot establish general semantic proof.
  r.update(campaign_id=CAMPAIGN_ID,campaign_file_sha256=file_sha(campaign),r4_receipt_sha256=file_sha(r4),templates=pin,
           sources=sources,machine=platform.machine(),cpu_affinity_count=len(os.sched_getaffinity(0)),
           executable_sha256=file_sha(exe),compiler=subprocess.check_output(['g++','--version'],text=True).splitlines()[0],
           independent_negative_control=bad,candidate_same_as_r4=all(pin[t]['baseline']['sha256']==pin[t]['candidate']['sha256'] for t in BASE),
           candidate_cost_pareto=(a['gates']<=b['gates'] and a['ccx']<=b['ccx'] and (a['gates']<b['gates'] or a['ccx']<b['ccx'])),
           scope='literal CX/CCX Boolean-permutation circuits on 100 disjoint offsets, full dirty 64-lane bitplane arrays; independent original row oracle. Native randomized replay is not a formal proof, physical QEC, or arbitrary entangled simulation.',
           workload_classes={'arithmetic':'covered by native gate replay','GHZ':'separate ideal stabilizer evidence, not included in arithmetic score','phase':'separate structured phase-state observables, not native CCX reduction','tensor':'separate structured MPS chart, not generic statevector','QEC':'separate modeled memory noise, not physical gate noise'},
           total_wall_ns=time.perf_counter_ns()-start)
  if tiles==100:require((b['gates'],b['ccx'])==(arith['gate_count'],arith['toffoli_like']),'R4 full cost mismatch')
  require(all(file_sha(P/k)==v for k,v in sources.items()),'source changed during replay')
  Path(out).write_text(json.dumps(r,sort_keys=True,indent=2));return r
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--root',type=Path,default=ROOT)
 p.add_argument('--campaign',type=Path);p.add_argument('--candidate',type=Path,nargs=2);p.add_argument('--expected',nargs=2);p.add_argument('--rounds',type=int,default=6)
 p.add_argument('--seed',type=int,default=20270101170153);p.add_argument('--tiles',type=int,default=100);p.add_argument('--candidate-workers',type=int,default=4)
 a=p.parse_args();print(json.dumps(run(a.out,a.root,a.campaign,a.candidate,a.expected,a.rounds,a.seed,a.tiles,a.candidate_workers),sort_keys=True))
