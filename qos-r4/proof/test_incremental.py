import copy,random,shutil
import pytest
from incremental_proof import certify,digest,ProofRefusal
from checkpoint_reopen import issue_anchor,reopen
from checkpoint_optimizer import run

def C(n,g,m=None):return {'version':'qos.circuit.v1','qubits':n,'gates':g,'measure':[]if m is None else m}
def test_incremental_reuse_and_fresh():
 s=C(5,[['X',0],['X',0],['CX',1,2],['CX',1,2],['CCX',1,3,4]])
 a=C(5,[['CX',1,2],['CX',1,2],['CCX',1,3,4]])
 b=C(5,[['CCX',1,3,4]])
 one=certify(s,a);assert one['counts']['fresh_anf_regions']==1 and one['counts']['literal_equal_regions']==1
 two=certify(s,b,prior_certificate=one,trusted_prior_sha256=digest(one))
 assert two['counts']['trusted_reused_regions']==1 and two['counts']['fresh_anf_regions']==1 and two['new_anf_work']<two['logical_anf_work']
 untrusted=certify(s,b,prior_certificate=one);assert untrusted['counts']['trusted_reused_regions']==0 and untrusted['counts']['fresh_anf_regions']==2
 assert two['counts']['source_gates_owned']==len(s['gates']) and two['counts']['candidate_gates_owned']==len(b['gates'])
 # A changed certificate must not satisfy the old external digest.
 corrupt=copy.deepcopy(one);next(iter(corrupt['proofs'].values()))['work']=0
 with pytest.raises(ProofRefusal):certify(s,b,prior_certificate=corrupt,trusted_prior_sha256=digest(one))

def test_union_support_and_barriers():
 s=C(5,[['X',0],['X',0],['X',1],['X',1],['H',2],['CX',3,4]])
 # New CNOT links two independently owned source regions. Must union
 # candidate support as well, then reject actual nonidentity.
 bad=C(5,[['CX',0,1],['H',2],['CX',3,4]])
 with pytest.raises(ProofRefusal):certify(s,bad)
 valid=C(5,[['CX',0,1],['CX',0,1],['H',2],['CX',3,4]])
 p=certify(s,valid);assert p['counts']['regions']==2 and p['regions'][0]['wire_count']==2 and p['opaque_barriers']==1
 for bad in (C(5,[['CX',3,4],['H',2]]), C(5,[['H',1],['CX',3,4]]), C(6,valid['gates']), C(5,valid['gates'],[0])):
  with pytest.raises(ProofRefusal):certify(s,bad)
 # Actual opaque phase gate is a barrier: exact phase semantics preserved.
 with pytest.raises(ProofRefusal):certify(C(3,[['Z',0]]),C(3,[]))

def test_relabel_and_same_run_reuse():
 s=C(6,[['CCX',0,1,2],['CCX',0,1,2],['CCX',3,4,5],['CCX',3,4,5]])
 p=certify(s,C(6,[]));assert p['counts']['fresh_anf_regions']==1 and p['counts']['same_run_reused_regions']==1 and len(p['proofs'])==1
 q=certify(s,C(6,[]),prior_certificate=p,trusted_prior_sha256=digest(p));assert q['new_anf_work']==0 and q['counts']['trusted_reused_regions']==1 and q['counts']['same_run_reused_regions']==1
 with pytest.raises(ProofRefusal):certify(s,C(6,[]),max_regions=1,fallback=False)
 f=certify(s,C(6,[]),max_regions=1);assert f['mode']=='full_fallback'and f['partial_work_before_fallback']>0
 with pytest.raises(ProofRefusal):certify(s,C(6,[]),limits={'max_work':1})

def test_dirty_general_random():
 rng=random.Random(22261)
 def evaluate(g,x):
  for op,*w in g:
   if op=='X':x^=1<<w[0]
   elif op=='CX':x^=((x>>w[0])&1)<<w[1]
   elif op=='CCX':x^=((x>>w[0])&(x>>w[1])&1)<<w[2]
   elif op=='SWAP':
    if ((x>>w[0])^(x>>w[1]))&1:x^=(1<<w[0])|(1<<w[1])
  return x
 for _ in range(120):
  g=[]
  for j in range(8):
   op=rng.choice(['X','CX','CCX','SWAP']);ar={'X':1,'CX':2,'CCX':3,'SWAP':2}[op];g.append([op,*rng.sample(range(6),ar)])
  a=g+list(reversed(g));c=C(6,a);z=C(6,[])
  assert certify(c,z)['passed'] and all(evaluate(a,x)==x for x in range(64))
  bad=C(6,a+[['X',0]])
  with pytest.raises(ProofRefusal):certify(c,bad)

def test_anchor_warm_fallback_and_tamper(tmp_path):
 src=C(4,[['CCX',0,1,2],['CCX',0,1,2],['CX',1,3]],[3,0]);db=tmp_path/'j.db'
 x=run(src,db);candidate=x['circuit'];receipt=x['receipt'];a=issue_anchor(src,candidate,receipt,db)
 pin=a['anchor_sha256'];anchor=a['anchor'];w=reopen(src,candidate,receipt,db,anchor=anchor,trusted_anchor_sha256=pin)
 assert w['mode']=='warm_external_anchor' and w['new_anf_work']==0 and w['anf_recomputed']is False
 u=reopen(src,candidate,receipt,db,anchor=anchor);assert u['mode']=='full_unanchored'and u['anf_recomputed']is True
 corrupt={**anchor,'checkpoint_sha256':'0'*64}
 with pytest.raises(ProofRefusal):reopen(src,candidate,receipt,db,anchor=corrupt,trusted_anchor_sha256=pin)
 with pytest.raises(ProofRefusal):reopen(src,candidate,{**receipt,'state':'paused'},db,anchor=anchor,trusted_anchor_sha256=pin)
 with pytest.raises(ProofRefusal):reopen(src,{**candidate,'measure':[0,3]},receipt,db,anchor=anchor,trusted_anchor_sha256=pin)
 db2=tmp_path/'bad.db';shutil.copyfile(db,db2)
 with db2.open('ab')as f:f.write(b'forged')
 with pytest.raises(ProofRefusal):reopen(src,candidate,receipt,db2,anchor=anchor,trusted_anchor_sha256=pin)
 wp=tmp_path/'j.db-wal';wp.write_bytes(b'pending')
 with pytest.raises(ProofRefusal):reopen(src,candidate,receipt,db,anchor=anchor,trusted_anchor_sha256=pin)
