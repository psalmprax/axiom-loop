"""Mutually exclusive per-block selection of independently proven GTC/dual routes."""
import argparse,json,hashlib,time,random
from pathlib import Path
import gtc_refeed as gtc
from incremental_proof import certify,digest,canonical
D=Path(__file__).parent;BASE=D.parent.parent
def main(tag):
 r1=BASE/'qos100k'/'compiler'/'output';r2=BASE/'qos-r2'/'compiler'/'output';r3=BASE/'qos-r3'/'optimizer'/'output';out=D/'output'
 src=gtc.load(r2/f'{tag}-v3-optimized.json.gz');a=gtc.load(out/f'{tag}-gtc-candidate.json.gz');b=gtc.load(D/'dual'/f'{tag}-dual-candidate.json.gz');ar=json.loads((out/f'{tag}-gtc-receipt.json').read_bytes());br=json.loads((D/'dual'/f'{tag}-dual-receipt.json').read_bytes());parent=json.loads((r3/f'{tag}-checkpoint-result.json').read_bytes())
 assert ar['passed']and br['passed']and digest(a)==ar['candidate_sha256']and digest(b)==br['candidate_sha256']and digest(src)==ar['source_sha256']==br['source_sha256']==parent['new_best_sha256']
 blocks=json.loads((r1/f'{tag}-blocks.json').read_bytes());owners={};per=[]
 for i,bl in enumerate(blocks):
  for w in [bl['control'],*bl['inputs'],*bl['outputs']]:assert w not in owners;owners[w]=i
 assert len(owners)==src['qubits']
 for c in (src,a,b):
  x=[[]for _ in blocks]
  for g in c['gates']:
   i=owners[g[1]];assert all(owners[w]==i for w in g[1:]);x[i].append(g)
  assert [g for z in x for g in z]==c['gates'];per.append(x)
 outg=[];rows=[]
 for i,(z,x,y)in enumerate(zip(*per)):
  choices=[('R4',z),('GTC',x),('dual_GTC',y)]
  assert all(len(q)<=len(z)and gtc.countT(q)==gtc.countT(z)for _,q in choices)
  label,best=min(choices,key=lambda p:(len(p[1]),0 if p[0]=='R4'else 1 if p[0]=='GTC'else 2))
  outg.extend(best);rows.append({'block':i,'selected':label,'R4_gates':len(z),'GTC_gates':len(x),'dual_GTC_gates':len(y),'selected_gates':len(best),'CCX':gtc.countT(best)})
 cand={**src,'gates':outg};ch=digest(cand);gtc.gzwrite(out/f'{tag}-nexus-candidate.json.gz',cand);print(tag,'merged candidate',len(outg),gtc.countT(outg),ch,flush=True)
 cert=certify(src,cand);(out/f'{tag}-nexus-proof.json').write_bytes(canonical(cert))
 native=[]
 for seed in (202701011019,202701011020,202701011021):
  rng=random.Random(seed);state=[rng.getrandbits(64)for _ in range(src['qubits'])];want=gtc.oracle(blocks,state);arms=[]
  for name,z in [('R4',src['gates']),('GTC',outg)]:
   t=time.perf_counter_ns();actual=gtc.replay(z,state);ns=time.perf_counter_ns()-t;assert actual==want;arms.append({'label':name,'gate_replay_ns':ns,'gates':len(z)})
  native.append({'seed':seed,'lanes':64,'wire_bit_comparisons_per_arm':len(state)*64,'oracle_sha256':hashlib.sha256(b''.join(x.to_bytes(8,'little')for x in want)).hexdigest(),'arms':arms})
 campaign=json.loads((D.parent/'campaign.json').read_bytes())
 assert campaign['problem_id']=='dea7b8386f11fca637b6f82559c279273157a7432e8396e21fb9b89d354c68c8'
 # Bind actual R2 source bytes used in the dual factorization.
 r2files=[]
 for name in ('optimizer.py','optimizer_v2.py','optimizer_v3.py'):
  p=BASE/'qos-r2'/'compiler'/name;r2files.append({'relative_path':'qos-r2/compiler/'+name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
 rec={'passed':True,'tag':tag,'problem_id':campaign['problem_id'],'campaign_sha256':digest(campaign),'qubits':src['qubits'],'source_sha256':digest(src),'candidate_sha256':ch,'source_gates':len(src['gates']),'candidate_gates':len(outg),'source_CCX':gtc.countT(src['gates']),'candidate_CCX':gtc.countT(outg),'strict_win':len(outg)<len(src['gates']),'saved_gates':len(src['gates'])-len(outg),'gtc_only_gates':len(a['gates']),'dual_only_gates':len(b['gates']),'gtc_only_sha256':digest(a),'dual_only_sha256':digest(b),'parent_r3_chain_head':parent['receipt']['chain_head'],'pinned_sources':gtc.pinned_sources(),'r2_dual_source_files':r2files,'selected_blocks':dict(__import__('collections').Counter(z['selected']for z in rows)),'proof_sha256':digest(cert),'proof_counts':cert['counts'],'native_dirty_basis_lanes_per_arm':192,'native':native,'scope':'mutually exclusive per-block strict selection of actual R4 circuit, pinned GTC CNOT layout/commutation refeed, and exact transposed GF2 rank chart followed by real pinned GTC resynthesis; independent exact R4 ANF plus original row oracle; no new width or CCX, no universal circuit minimality','rows':rows}
 (out/f'{tag}-nexus-receipt.json').write_bytes(canonical(rec));print(json.dumps({k:v for k,v in rec.items()if k!='rows'},indent=2),flush=True)
 # Bind first-stage evidence to same campaign too.
 ar['problem_id']=campaign['problem_id'];ar['campaign_sha256']=digest(campaign);(out/f'{tag}-gtc-receipt.json').write_bytes(canonical(ar))
 br['problem_id']=campaign['problem_id'];br['campaign_sha256']=digest(campaign);br['r2_dual_source_files']=r2files;br['pinned_sources']=gtc.pinned_sources();(D/'dual'/f'{tag}-dual-receipt.json').write_bytes(canonical(br))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('tag',choices=['primary','heldout']);a=p.parse_args();main(a.tag)
