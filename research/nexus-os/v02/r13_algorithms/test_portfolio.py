"""Exercise real AXIOM-LOOP checkpoint continuation and fail-closed gates."""
import argparse,json,shutil,tempfile,ctypes as C
from pathlib import Path
from axiom_loop.nexusq import algorithm_portfolio as A,scientific_portfolio as P,scientific_dispatch as R

def run(lib,out):
 with tempfile.TemporaryDirectory(prefix='r13-native-portfolio-') as d:
  root=Path(d)/'active';a=A.run(lib,root,3);assert a['fresh_tracks']==['qft','qpe','grover'] and not a['complete']
  b=A.run(lib,root,4);assert b['fresh_tracks']==['shor','vqe','qaoa','hhl'] and b['complete'] and b['reused_tracks']==3
  p=root/'algorithm-portfolio.json';original=p.read_bytes();c=A.run(lib,root,7);assert not c['fresh_tracks'] and c['fresh_algorithm_cases']==0 and p.read_bytes()==original and c['checkpoint_sha256']==b['checkpoint_sha256']
  failures=[]
  # Lock control, no extra lock owner or writes while held.
  with P.lockdir(root):
   try:A.run(lib,root,1)
   except BlockingIOError:failures.append('concurrent_lock_refused')
   else:raise AssertionError('lock accepted')
  assert p.read_bytes()==original
  # Two distinct semantic tamper cases (seal intact and invalidated), no mutation on refusal.
  for reseal in (False,True):
   tam=Path(d)/('tamper-reseal' if reseal else 'tamper-raw');shutil.copytree(root,tam);q=tam/'algorithm-portfolio.json';x=json.loads(q.read_bytes());x['tracks']['qft']['cases'][0]['decision']='reject_semantic_regression'
   if reseal:x['seal']=R.digest({k:v for k,v in x.items() if k!='seal'})
   R.atomic_json(q,x);old=q.read_bytes()
   try:A.run(lib,tam,1)
   except (ValueError,AssertionError):failures.append('semantic_resealed_refused' if reseal else 'raw_tamper_refused')
   else:raise AssertionError('tamper accepted')
   assert q.read_bytes()==old
  stale=Path(d)/'changed.so';stale.write_bytes(Path(lib).read_bytes()+b'\0');
  try:A.run(stale,root,1)
  except ValueError:failures.append('changed_binary_refused')
  else:raise AssertionError('stale accepted')
  assert p.read_bytes()==original
  # Deliberately refused candidate through actual ABI wrapper; immutable output.
  native=A.load_lib(lib)
  def refuse_candidate(src,n,out):
   if src.startswith(b'algorithm opt-'):return 2
   return native(src,n,out)
  negative=A.evaluate_track(refuse_candidate,'qft',[[2,1,0,1]])
  assert negative['summary']['rejected']==1 and negative['summary']['preferred']==0 and negative['cases'][0]['decision']=='reject_refused_candidate'
  failures.append('candidate_refusal_retains_incumbent')
  s=b['summaries'];total=sum(t['cases'] for t in s.values());assert total==a['fresh_algorithm_cases']+b['fresh_algorithm_cases'] and all(t['rejected']==0 and t['semantic_verified']==t['cases'] for t in s.values());assert len(failures)==5
  output={'schema':'nexus.r13.portfolio-acceptance.v1','first':a,'resume':b,'no_op':c,'controls':failures,'total_cases':total,'no_source_default_replacement':True}
  R.atomic_json(out,output)
  return output
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('library',type=Path);p.add_argument('out',type=Path);a=p.parse_args();print(json.dumps(run(a.library,a.out),indent=2))
