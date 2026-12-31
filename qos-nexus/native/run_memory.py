"""Full-state native replay, independently regenerated tile oracle, no full input/want duplicate."""
from pathlib import Path
import argparse,json,subprocess,tempfile,time
from run_native import ROOT,P,BASE,CAMPAIGN_ID,file_sha,read_json,digest,require,write_gate_tape,write_oracle

def run(out,native_receipt,candidates,root=ROOT):
 root=Path(root);r=read_json(native_receipt)
 require(r['campaign_id']==CAMPAIGN_ID and r['passed'] and r['qubits']==10_000_000 and len(candidates)==2,'pinned native pair required')
 c=read_json(root/'qos-nexus/campaign.json')
 require(c['problem_id']==CAMPAIGN_ID and digest(c['problem'])==CAMPAIGN_ID and file_sha(root/'qos-nexus/campaign.json')==r['campaign_file_sha256'],'campaign mismatch')
 src={name:file_sha(P/name) for name in ('run_memory.py','memory_replay.cpp','native_replay.cpp','run_native.py')}
 t=time.perf_counter_ns()
 with tempfile.TemporaryDirectory() as tmp:
  w=Path(tmp);cp=[];op=[];pins={}
  for k,tag in enumerate(BASE):
   cand=w/(tag+'.bin');oracle=w/(tag+'-oracle.bin')
   expected=r['templates'][tag]['candidate']['sha256']
   pin=write_gate_tape(cand,candidates[k],expected)
   require(pin==r['templates'][tag]['candidate'],'native candidate/tape mismatch')
   o=write_oracle(oracle,root/'qos100k/compiler/output'/f'{tag}-blocks.json',BASE[tag][2])
   require(o==r['templates'][tag]['oracle'],'native oracle mismatch');cp.append(cand);op.append(oracle);pins[tag]={'candidate':pin,'oracle':o}
  for name in ('memory_replay.cpp','native_replay.cpp'):
   (w/name).write_bytes((P/name).read_bytes());require(file_sha(w/name)==src[name],'source changed before compile')
  exe=w/'mem-replay';subprocess.run(['g++','-O3','-std=c++17','-pthread',str(w/'memory_replay.cpp'),'-lcrypto','-o',str(exe)],check=True)
  arm=r['arms'][-1]
  result=json.loads(subprocess.check_output([str(exe),*map(str,cp+op),str(r['tiles']),str(r['rounds_timed']),str(r['seed']),str(arm['threads'])]))
  require(result['passed'] and result['input_sha256']==r['input_sha256'] and result['oracle_sha256']==r['oracle_sha256']==result['output_sha256']==arm['output_sha256'],'streamed replay digest mismatch')
  require(result['gates']==arm['gates'] and result['ccx']==arm['ccx'] and result['dirty_bit_comparisons']==r['dirty_bit_comparisons_per_arm'] and result['changed_wordplanes']==r['changed_wordplanes'],'streamed replay coverage mismatch')
  require(all(file_sha(P/k)==v for k,v in src.items()),'source changed during replay')
  result.update(campaign_id=CAMPAIGN_ID,native_receipt_sha256=file_sha(native_receipt),sources=src,templates=pins,executable_sha256=file_sha(exe),
        baseline_allocated_state_bytes=r['allocated_state_bytes'],scope='same actual full resident 10M state; independently regenerate per-tile original input/expected rows, compare full outputs and SHA; reduces verification-state allocation, not virtual qubit width or arbitrary-state complexity.',
        total_wall_ns=time.perf_counter_ns()-t)
  Path(out).write_text(json.dumps(result,sort_keys=True,indent=2));return result
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',required=True,type=Path);p.add_argument('--native',required=True,type=Path);p.add_argument('--candidate',nargs=2,type=Path,required=True)
 a=p.parse_args();print(json.dumps(run(a.out,a.native,a.candidate),sort_keys=True))
