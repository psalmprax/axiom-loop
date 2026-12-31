"""Pinned native and cross-repository quantum proof adapters; no promotion by partial receipts."""
import copy,hashlib,json,math,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
PINS={'axiom-loop':'91fe28bb09c20a22acb2413d4f656a30fd34bdf4','axiom-gtc':'eed94a2069f0011530ac3030bf68c30ec777ab29'}
RAW='90576c7f55b5f2a596c3e5ad83e3414489e1e62407e627195f29603d05c97cac'
ASSET_UNITS=tuple(range(57,68))
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):return json.loads(Path(p).read_text())
def run_case(unit_id,repos):
 if unit_id not in range(49,69):raise ValueError('quantum unit outside 49–68')
 G='axiom-gtc';L='axiom-loop';g='src/axiom_gtc/';l='axiom_loop/quantum/';geo='axiom_loop/geometry/'
 sys.path[:0]=[str(Path(repos[G])/'src'),str(repos[L]),str(repos['science']),str(repos['mag-grav']),str(Path(repos['non-neural-program-search'])/'src')]
 from axiom_loop.quantum.model import Circuit,resources
 from axiom_loop.quantum.verify import evaluate,certify
 from axiom_loop.quantum.official_gate import validate_receipt,promotion
 from axiom_gtc.omega_affine_compiler import gaussian,compile_affine
 def src(repo,path):
  base=Path(repos[repo]);rev=subprocess.check_output(['git','-C',str(base),'rev-parse','HEAD'],text=True).strip()
  if rev!=PINS[repo]:raise ValueError('unapproved source revision')
  return dict(repository='psalmprax/'+repo,revision=rev,path=path,sha256=sha(base/path))
 sources=[]
 def add(*pairs):sources.extend(src(*x) for x in pairs)
 def clean(value):
  # Explicitly label printed binary64 approximations rather than treating them as exact scalars.
  if isinstance(value,float):return format(value,'.17g')
  if isinstance(value,(tuple,list)):return [clean(v) for v in value]
  if isinstance(value,dict):return {k:clean(v) for k,v in value.items()}
  return value
 def out(check,observed,expected,scope):return dict(unit_id=unit_id,passed=bool(check),observed=clean(observed),expected=clean(expected),scope=scope,sources=sources)
 def linked(result,inputs,circuit):
  import axiom_loop
  contract=HERE.parent/'contract'/'axiom_loop'
  if contract.is_dir() and str(contract) not in axiom_loop.__path__:axiom_loop.__path__.append(str(contract))
  from axiom_loop.nexus.contract import make_problem,make_candidate,make_receipt
  p=make_problem(domain='quantum',inputs=clean(inputs),objective=result['scope'],assumptions=['Exact bounded signed reversible computational-basis semantics'],constraints=['All 16 logical assignments verified; no universal circuit claim'],provenance=sources)
  c=make_candidate(p,producer=sources[0],result={'circuit':clean(circuit.data()),'resources':resources(circuit)},provenance=sources)
  r=make_receipt(p,c,verifier=sources[2],status='pass' if result['passed'] else 'fail',checks=[{'name':'signed state equivalence','passed':result['passed'],'evidence':result['observed']}],provenance=sources)
  return dict(result,problem=p,candidate=c,receipt=r)
 A=Path(repos.get('artifacts') or HERE/'assets');n=unit_id
 if n in (49,50):
  add((G,g+'omega_affine_compiler.py'),(L,l+'model.py'),(L,l+'verify.py'))
  claim=dict(rows=(3,2,4,8),offset=5,phase_mask=6,phase_constant=1);w=(3,7,9,20)
  if n==50:
   try:compile_affine(claim,(),w)
   except ValueError as e:return out(True,str(e),'wrong synthesis path refused','negative affine compiler control')
   return out(False,'accepted','refused','negative affine compiler control')
  c=Circuit(w,(),compile_affine(claim,gaussian(claim['rows']),w));bad=[]
  for x in range(16):
   y,ancillary,phase=evaluate(c,x);expected=tuple((wire,((row&x).bit_count()^(claim['offset']>>i))&1) for i,(wire,row) in enumerate(zip(w,claim['rows'])))
   if y!=expected or ancillary or phase!=((x&6).bit_count()^1)&1:bad.append(x)
  return linked(out(not bad,dict(assignments=16,mismatches=bad,resources=resources(c)),dict(mismatches=0),'GTC affine compiler → independent LOOP signed scalar simulator'),dict(claim=claim,wires=w),c)
 if n in (51,52):
  add((G,g+'omega_nonlinear_compiler.py'),(L,l+'model.py'),(L,l+'verify.py'))
  from axiom_gtc.omega_nonlinear_compiler import affine_product
  ref=Circuit((0,1,2,3),(),(('NEG',),('Z',0),('CZ',1,2),('CCX',0,1,2),('CCX',0,1,3)))
  gates=affine_product(dict(outputs=((1,),(2,),(4,3),(8,3)),phase=(0,1,6)),4)
  if n==52:gates=tuple(g for g in gates if g[0]!='NEG')
  c=Circuit(ref.wires,(),tuple(gates));r=certify(ref,c).data()
  if n==52:return out(r['status']=='REJECT_COUNTEREXAMPLE',r,'signed counterexample','negative global-phase tamper')
  return linked(out(r['status']=='EXACT' and r['assignments']==16 and resources(c)['toffoli']==1,r,'16 exact signed states, one CCX vs two','GTC nonlinear geometry → LOOP exact proof'),dict(reference=ref.data(),claim=dict(outputs=((1,),(2,),(4,3),(8,3)),phase=(0,1,6))),c)
 if n in (53,54):
  add((L,geo+'engine.py'),(L,geo+'charts.py'),(L,geo+'reversible.py'))
  from axiom_loop.geometry import GeometryEngine,verify_receipt
  p={'kind':'boolean','input_bits':3,'target':[136,160]};r=GeometryEngine().boolean(3,p['target'],beam=4,max_gates=2,max_dimension=7,products_cap=10000)
  if n==54: p['target']=[137,160]
  ok=verify_receipt(p,r)
  return out(ok==(n==53),dict(verified=ok,cost=r['cost'],certificate=r['certificate']),n==53,'GEO Boolean certificate replay' if n==53 else 'negative geometry semantic target mutation')
 if n in (55,56):
  add((G,g+'r37_unified_compiler.py'))
  from axiom_gtc.r37_unified_compiler import compile_task
  if n==55:
   r=compile_task('observables',payload=dict(n=2,gates=[('H',0),('CX',0,1)],observables=[(0,3),(3,0)]));v=[float(x['estimate']) for x in r['results']]
   return out(r['admitted'] and all(abs(x-1)<1e-12 for x in v),dict(estimates=v,admitted=r['admitted']),[1,1],'Bell stabilizer observables via pinned GTC')
  r=compile_task('spectral-search',payload=dict(m=2,n=3,modes=[[1,0,0],[0,1,0]],weights=[1,-1]));v=int(r['certificate'].optimum_twice)
  return out(v==4,v,4,'GTC finite spectral optimization certificate')
 add((L,l+'official_gate.py'))
 if n==68:
  try:promotion('dqi',{}, {},'a','b',salts=(7,7))
  except ValueError as e:return out(str(e)=='need distinct salts',str(e),'distinct salts required','negative paired promotion gate')
  return out(False,'accepted','refused','negative paired promotion gate')
 if not A.is_dir():return out(False,{'missing':str(A)},'private artifact directory present','artifact profile unavailable; not a pass')
 p=A/'cost58/fourier10-301230114500-receipt.json';r=read(p)
 if n==57:
  observed=dict(raw=sha(A/'cost58.kmb'),gzip=sha(A/'AXIOM-R13-Multirow-Cost58-F1-889Q.kmb.gz'),receipt_hash=r['circuit_sha256']);return out(observed==dict(raw=RAW,gzip='f0fc3c52c1983525bd07b0aff37e1c13097949de0521e7aff1860955a0f94e02',receipt_hash=RAW),observed,'exact frozen raw, gzip and receipt hashes','binary identity, not replay')
 if n==58:
  actual=dict(native=sha(A/'contest/kickmix/kickmix.so'),verifier=sha(A/'contest/verifiers/dqi/verify_submission_dqi.py'));expected=dict(native=r['native_sha256'],verifier=r['verifier_sha256']);return out(actual==expected,actual,expected,'original simulator/verifier artifact provenance')
 if n==59:
  import numpy as np
  rows=r['batches'];ss=np.random.SeedSequence(r['seed_sequence'],pool_size=8).generate_state(400,dtype=np.uint64).reshape(-1,2,4)
  valid=all(b['batch']==i and b['shots']==2048 and [b['input_rng'],b['sim_seed']]==[int.from_bytes(z,'little') for z in ss[i]] and not any(b[k] for k in ('value_errors','raw_phase_errors','exclusive_phase_errors','mask_errors','ancilla_errors','value_error_indices','raw_phase_error_indices','mask_error_indices')) for i,b in enumerate(rows))
  total=sum(b['shots'] for b in rows);active=sum(b['active_T_total'] for b in rows)
  return out(valid and len(rows)==50 and total==102400 and active/total==r['mean_active_T'],dict(batches=len(rows),shots=total,active_T_total=active,seed_derivation=valid),dict(batches=50,shots=102400),'archived official-core accounting, not fresh execution')
 if n==60:
  eps=-math.expm1(-128*math.log(2)/r['total_shots']);score=math.log(2)/-math.log(.5+2*math.sqrt(eps))*r['width']**2*r['mean_active_T']
  return out(math.isclose(score,r['partial_core_score'],rel_tol=1e-13) and math.isclose(eps,r['effective_error'],rel_tol=1e-13),dict(effective_error=eps,core_score=score),dict(effective_error=r['effective_error'],core_score=r['partial_core_score']),'independent statistical formula replay of archived core')
 if n==61:
  baseline=305730597483.9385;comparison=r['partial_core_score']/baseline-1
  return out(comparison>0,dict(candidate=r['partial_core_score'],GEO=baseline,relative_loss=comparison,admitted=False),'Cost58 not promoted over GEO','archived matched core comparison, GEO value from archived README')
 if n==62:
  try:validate_receipt('dqi',r,RAW)
  except ValueError as e:return out(True,str(e),'full-CLI promotion refused','core receipt is not full official CLI')
  return out(False,'accepted','refused','core receipt is not full official CLI')
 D=A/'components/trillion2-native'
 if n in (63,64):
  base='endpoint-borrowed' if n==63 else 'endpoint-normalize63'; rr=read(D/(base+'-receipt.json'));rows=rr['rows'];hashes=all(sha(D/(('endpoint-borrowed32' if n==63 else base)+'-'+b['mode']+'.kmb'))==b['sha256'] for b in rows)
  v=read(D/(base+('-actual-receipt.json' if n==63 else '-native-receipt.json')))
  if n==63:ok=v['exact_trap_jets']==48 and v['full_physical_roundtrip_restoration'] and v['signed_phase_restored'];obs=dict(width=865,exact_trap_jets=v['exact_trap_jets'],lanes=v['lanes'],roundtrip=v['full_physical_roundtrip_restoration'])
  else:ok=v['total_signed_lanes']==4204 and all(all(x==0 for k,x in row.items() if k.endswith(('mismatches','ancilla','phase'))) for row in v['rows']);obs=dict(width=884,lanes=v['total_signed_lanes'],roundtrip_T=rows[-1]['T'])
  return out(hashes and ok,dict(**obs,artifact_hashes_match=hashes,scope='isolated component'),dict(exact=True,scope='isolated component'),'archived component verification; no complete 887Q decoder')
 if n in (65,66):
  proc=subprocess.run(['python3.13',str(HERE/'native_replay.py'),str(A.resolve()),'full' if n==65 else 'leaf'],capture_output=True,text=True,timeout=240,check=True);v=json.loads(proc.stdout.strip().splitlines()[-1]);ok=all(x==0 for k,x in v.items() if k.endswith('_errors'))
  ok=ok and (v['width']==889 and v['static_T']==334710 and v['instructions']==55830995 if n==65 else v['width']==21 and v['static_T']==19)
  return out(ok,v,'zero errors in fresh bounded replay','fresh original native simulator: bounded 512 official-distribution core shots' if n==65 else 'fresh exhaustive isolated GF64 signed trace map')
 if n==67:
  component=read(D/'endpoint-normalize63-native-receipt.json');claim=dict(component,width=887,circuit_sha256=RAW)
  try:validate_receipt('dqi',claim,RAW)
  except ValueError as e:return out(True,str(e),'isolated 884Q component cannot promote as full 887Q decoder','negative component masquerade')
  return out(False,'accepted','refused','negative component masquerade')
 raise AssertionError(n)
