import json,gzip,hashlib,time,statistics,subprocess,os,sys,pathlib,re
base=pathlib.Path(__file__).parent.resolve(); os.chdir(base)
sys.path[:0]=[str(base/'gtc/benchmarks'),str(base/'gtc/src')]
import torch
import stem_fast_proof_execution as exact,stem_verified_memory as mem,stem_bounded_weight_repair as br,stem_learned_case_focusing as focus,stem_independent_panel as ind,stem_selective_proof_routing as routing
torch.set_num_threads(1);torch.set_num_interop_threads(1)
pp=base/'loop/runs/cross-verified-pilot/confirmation-panel.json.gz';rows=routing.load(pp)
assert all(r['expected'] or ind.verify_model(r['formula'],r['countermodel']) for r in rows)
rows=[r for r in rows if r["expected"]]
idx=exact.IndexedMemory(mem.VerifiedMemory.load(base/'gtc/benchmarks/data/stem-verified-memory.json'));model,_=br.load('classical',261264); models={'classical':exact.n.NativeRanker(model,'classical')}
def formula(f):
 if isinstance(f,str):return 'False' if f=='F' else f
 op,a,b=f;return '('+formula(a)+{'I':' → ','A':' ∧ ','O':' ∨ '}[op]+formula(b)+')'
header='import Mathlib.Tactic.ITauto\nset_option maxHeartbeats 200000\nvariable (P Q R S : Prop)\n'
out=[header]; audits=[header]
for i,r in enumerate(rows):
 f=formula(r['formula']);n=f't_{i:03d}'
 if r['expected']:
  declaration=f'theorem {n} : {f} := by itauto'
  out.append(declaration);audits.extend([declaration,f'#print axioms {n}'])
 else:
  declaration=f'example : True := by\n  fail_if_success have : {f} := by itauto\n  trivial'
  out.append(declaration);audits.append(declaration)
mathlib=base/'mathlib'; (mathlib/'PositiveBatch.lean').write_text('\n'.join(out)+'\n'); (mathlib/'PositiveAudit.lean').write_text('\n'.join(audits)+'\n');(mathlib/'ImportOnly.lean').write_text(header)
env=dict(os.environ,PATH=str(base/'lean/bin')+':'+os.environ['PATH'])
# precompute lean path so timings do not include lake startup
lean_path=subprocess.check_output([str(base/'lean/bin/lake'),'env','printenv','LEAN_PATH'],cwd=mathlib,env=env,text=True).strip();env['LEAN_PATH']=lean_path
cmd=[str(base/'lean/bin/lean'),'--threads=1']
def lean_run(file):
 start=time.perf_counter();p=subprocess.run([*cmd,file],cwd=mathlib,env=env,capture_output=True,text=True,timeout=60);elapsed=time.perf_counter()-start
 if p.returncode:raise RuntimeError(p.stdout+p.stderr)
 return elapsed,p.stdout+p.stderr
_,audit_log=lean_run('PositiveAudit.lean');(base/'audit.log').write_text(audit_log)
assert audit_log.count('does not depend on any axioms')==144,audit_log
# Kernel-check actual AXIOM proofs every repetition, not only its Python checker.
import stem_theorem_search as t
proof_path=mathlib/'AxiomBatch.lean'
def axiom_run():
 start=time.perf_counter();terms=[]
 r=focus.evaluate(rows,'forward_then_classical',128,models,idx,terms)
 n=t.export_lean({'axiom':{'heldout':terms}},proof_path)
 assert n==144
 wall,_=lean_run('AxiomBatch.lean')
 return r,time.perf_counter()-start,wall
# audit axiom-free separately
terms=[];focus.evaluate(rows,'forward_then_classical',128,models,idx,terms)
t.export_lean({'axiom':{'heldout':terms}},proof_path)
with (mathlib/'AxiomAudit.lean').open('w') as f:f.write(proof_path.read_text()+'\n'+'\n'.join(f'#print axioms axiom_{i}' for i in range(144))+'\n')
_,log=lean_run('AxiomAudit.lean');assert log.count('does not depend on any axioms')==144
(base/'axiom-audit.log').write_text(log)
# Warm filesystem and models; run both in interleaved order.
lean_run('PositiveBatch.lean');focus.evaluate(rows,'forward_then_classical',128,models,idx)
results=[]
for j in range(5):
 record={}
 for arm in (['axiom','lean'] if j%2==0 else ['lean','axiom']):
  if arm=='axiom':record[arm],record['axiom_end_to_end'],record['axiom_kernel_seconds']=axiom_run()
  else:record[arm+'_seconds'],_=lean_run('PositiveBatch.lean')
 record['lean_import_seconds'],_=lean_run('ImportOnly.lean');results.append(record);print(j,record['axiom']['seconds'],record['axiom_end_to_end'],record['axiom_kernel_seconds'],record['lean_seconds'],record['lean_import_seconds'],flush=True)
assert all(sum(r['proved'] for r in x['axiom']['rows'])==144 for x in results)
path=base/'external-positive-calibration.json';path.write_text(json.dumps({'scope':'already disclosed 144 positive formulas, not novel-family holdout; both include actual Lean kernel verification, AXIOM model already loaded, Lean import included, no equal-resource or broad superiority claim','panel_sha256':hashlib.sha256(pp.read_bytes()).hexdigest(),'lean_accepted':144,'lean_axiom_free':144,'repeats':results},indent=2)+'\n');print('MEDIAN',statistics.median(x['axiom']['seconds'] for x in results),statistics.median(x['lean_seconds'] for x in results),statistics.median(x['lean_import_seconds'] for x in results))
