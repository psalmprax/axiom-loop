import os,copy,sqlite3,json,subprocess,sys,multiprocessing
from pathlib import Path
import pytest
from checkpoint_optimizer import *
from semantic_proof import verify,ProofRefusal,metric
HERE=Path(__file__).parent
calls=[]
def a(c):
 calls.append(('a',digest(c)))
 # The first identical X pair is removed.
 if c['gates'][:2]==[['X',0],['X',0]]:c['gates']=c['gates'][2:]
 return c
def b(c):
 calls.append(('b',digest(c)))
 if c['gates'][-2:]==[['X',1],['X',1]]:c['gates']=c['gates'][:-2]
 return c
def bad(c):
 c['gates']=[];return {'circuit':c,'receipt':{'verified':True}}
def wrong_measure(c):
 c['gates']=[];c['measure']=list(reversed(c['measure']));return c
def wrong_phase(c):
 c['gates']=[g for g in c['gates']if g[0]!='Z'];return c
def crash(c):
 if os.environ.get('QOS_TEST_CRASH')=='1':os._exit(47)
 return b(c)
def concurrent(c):
 # Only test-side trace, never a production pass.
 with open(os.environ['QOS_TEST_CALLS'],'a')as f:f.write(digest(c)+'\n');f.flush();os.fsync(f.fileno())
 return a(c)
def c0():return {'version':'qos.circuit.v1','qubits':3,'gates':[['X',0],['X',0],['CCX',0,1,2],['X',1],['X',1]],'measure':[2,0,1]}
def reg(*p):return [Pass(x.__name__,'1',x)for x in p]

def test_restart_matches_uninterrupted(tmp_path):
 src=c0();r=reg(a,b);one=run(src,tmp_path/'a.db',max_new_passes=1,registry=r)
 assert one['receipt']['state']=='paused'and one['receipt']['accepted']==1
 seen=len(calls);two=run(src,tmp_path/'a.db',registry=r)
 assert verify_selection(src,two['circuit'],two['receipt'],db_path=tmp_path/'a.db',registry=r)
 # Completed first attempt must never be invoked again on exact input.
 assert ('a',digest(src))not in calls[seen:]
 three=run(src,tmp_path/'b.db',registry=r)
 assert two==three and metric(two['circuit'])=={'gates':1,'toffoli_like':1}
 before=len(calls);assert run(src,tmp_path/'a.db',registry=r)==two and len(calls)==before

def test_add_pass_preserves_lineage_and_completed_attempts(tmp_path):
 src=c0();f=tmp_path/'x.db';r1=reg(a);x=run(src,f,registry=r1)
 old_hash=x['receipt']['best_sha256'];n=x['receipt']['cursor'];before=len(calls)
 r2=reg(a,b);assert engine_identity(r1)!=engine_identity(r2)
 y=run(src,f,registry=r2)
 assert y['receipt']['lineage']==x['receipt']['lineage'] and y['receipt']['records'][:n]==x['receipt']['records']
 assert ('a',old_hash)not in calls[before:] and y['receipt']['best_metric']['gates']==1
 assert verify_selection(src,y['circuit'],y['receipt'],db_path=f,registry=r2)
 assert not verify_selection(src,y['circuit'],y['receipt'],registry=r1)

def test_reject_bad_and_tamper(tmp_path):
 src=c0();f=tmp_path/'x.db';r=reg(bad,wrong_measure)
 x=run(src,f,registry=r);assert x['receipt']['accepted']==0 and x['receipt']['rejected']==2 and x['circuit']==src
 assert all(z['reason']=='proof_semantics_refused'for z in x['receipt']['records'])
 assert x['receipt']['state']=='budget' and len(x['receipt']['blocked_passes'])==2
 assert verify_selection(src,x['circuit'],x['receipt'],db_path=f,registry=r)
 t=copy.deepcopy(x['receipt']);t['records'][0]['reason']='fake';assert not verify_selection(src,x['circuit'],t,registry=r)
 t=copy.deepcopy(x['receipt']);t['chain_head']='0'*64;assert not verify_selection(src,x['circuit'],t,registry=r)
 q=sqlite3.connect(f);q.execute("UPDATE artifacts SET payload=? WHERE hash=?",(b'bad',digest(src)));q.commit();q.close()
 assert not verify_selection(src,x['circuit'],x['receipt'],db_path=f,registry=r)
 with pytest.raises(JournalError):run(src,f,registry=r)

def test_adopt_and_budgets(tmp_path):
 src=c0();best=a(copy.deepcopy(src));prior={'passed':True,'source_sha256':digest(src),'v3_sha256':digest(best)};f=tmp_path/'a.db'
 assert adopt(src,best,prior,f)['adopted'];assert adopt(src,best,prior,f)['already_incumbent']
 with pytest.raises(JournalError):adopt(src,best,{'passed':True},f)
 r=reg(b);z=run(src,f,max_rounds=1,registry=r);assert z['receipt']['state']=='budget'and z['circuit']==best
 paused=run(src,f,max_seconds=0,registry=r);assert paused['receipt']['state']=='paused'
 # A paused receipt cannot be changed to converged with pending passes.
 tampered={**paused['receipt'],'state':'converged'};assert not verify_selection(src,paused['circuit'],tampered,registry=r)
 z=run(src,f,registry=r);assert z['receipt']['state']=='converged'and z['receipt']['accepted']==2
 assert verify_selection(src,z['circuit'],z['receipt'],db_path=f,registry=r)
 f2=tmp_path/'budget.db';z=run(src,f2,registry=reg(a),proof_limits={'max_work':1})
 assert z['receipt']['state']=='budget'and z['receipt']['records'][0]['reason']=='proof_budget_refused'
 y=run(src,f2,registry=reg(a));assert y['receipt']['accepted']==1 and y['receipt']['state']=='converged'

def test_opaque_barriers_and_general_anf():
 src={'version':'qos.circuit.v1','qubits':4,'gates':[['H',0],['CCX',0,1,2],['CX',2,3],['CCX',0,1,2],['Z',3]],'measure':[0,2]}
 # Conjugation of CNOT by Toffoli yields extra CCX to target.
 cand={**src,'gates':[['H',0],['CX',2,3],['CCX',0,1,3],['Z',3]]}
 assert verify(src,cand)['passed']
 for g in ([['H',0],['CX',2,3],['Z',3]], [['H',0],['CX',2,3],['CCX',0,1,3]], [['CX',2,3],['CCX',0,1,3],['H',0],['Z',3]]):
  with pytest.raises(ProofRefusal):verify(src,{**src,'gates':g})
 with pytest.raises(ProofRefusal):verify(src,{**cand,'measure':[2,0]})
 with pytest.raises(ProofRefusal):verify(src,{**cand,'qubits':5})

def test_actual_crash_atomic(tmp_path):
 src=c0();f=tmp_path/'crash.db';r=reg(a);x=run(src,f,registry=r)
 env=os.environ.copy();env['PYTHONPATH']=str(HERE);env['QOS_TEST_CRASH']='1'
 p=subprocess.run([sys.executable,'-c','from test_checkpoint import *;run(c0(),sys.argv[1],registry=reg(crash))',str(f)],env=env)
 assert p.returncode==47
 # Prior state survives real abrupt process exit, no half-record.
 assert run(src,f,registry=r)==x
 y=run(src,f,registry=reg(crash));assert y['receipt']['records'][:x['receipt']['cursor']]==x['receipt']['records'] and y['receipt']['accepted']==2
 assert verify_selection(src,y['circuit'],y['receipt'],db_path=f,registry=reg(crash))

def test_concurrent_single_attempt(tmp_path):
 f=tmp_path/'workers.db';log=tmp_path/'calls';env=os.environ.copy();env['PYTHONPATH']=str(HERE);env['QOS_TEST_CALLS']=str(log)
 code='from test_checkpoint import *;run(c0(),sys.argv[1],registry=reg(concurrent))'
 ps=[subprocess.Popen([sys.executable,'-c',code,str(f)],env=env)for _ in range(3)]
 assert all(p.wait()==0 for p in ps)
 x=run(c0(),f,registry=reg(concurrent));records=x['receipt']['records'];lines=log.read_text().splitlines()
 assert len(lines)==len(set(lines))==len(records)==2
 assert x['receipt']['state']=='converged'
