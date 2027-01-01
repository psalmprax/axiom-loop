"""NEXUS R2 private native component study. Missing private artifacts are explicit exclusions."""
from pathlib import Path
import hashlib,subprocess,sys,tempfile,json,os
P=Path(__file__).resolve().parent
PIN='91fe28bb09c20a22acb2413d4f656a30fd34bdf4'
RAW='2279b0f8f7162783ef23529f09a835bb1938127480e743aaea6164a151b36060'
FULL='912dd04d09fa6ed7f0c58d9f67ab6384e2bf961140e4109a4be11cc6720824bc'
FWD='51456dd38ff9d47b35c15e39de6f04b01b8af6f6aece3724e4ca166142590f8d'
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
REQUIRED=('f1cost52.kmb','strict-native-fixture-receipt.json','narrow/narrow-delivery/chart/frozen.npz','contest/contest/kickmix/kickmix.so','contest/contest/verifiers/dqi/verify_submission_dqi.py','components/trillion2-native/arithmetic.zip','components/trillion2-width/projection-plan.json','components/trillion2-width/actual864-path-projected12-width887-forward-reorder1.kmb','components/trillion2-native/endpoint-borrowed32-forward.kmb','components/trillion2-native/endpoint-borrowed32-reverse.kmb','components/trillion2-native/endpoint-normalize63-forward.kmb','components/trillion2-native/endpoint-normalize63-reverse.kmb')
def run_study(repos):
 a=Path(repos.get('quantum_artifacts') or repos.get('artifacts') or P/'assets').resolve()
 missing=[p for p in REQUIRED if not (a/p).is_file()]
 scope='887-qubit conservative terminal selection, exact D35 and coefficient query with signed cleanup; not complete decoder'
 if missing:return dict(passed=False,excluded=True,scope=scope,sources=[],missing_artifacts=missing,admitted=False)
 repo=Path(repos['axiom-loop']);rev=subprocess.check_output(['git','-C',str(repo),'rev-parse','HEAD'],text=True).strip();assert rev==PIN
 rel='axiom_loop/quantum/official_gate.py';src=dict(repository='psalmprax/axiom-loop',revision=rev,path=rel,sha256=sha(repo/rel))
 # Fail closed: source and archive pins are checked before running the native driver.
 assert sha(a/'f1cost52.kmb')==RAW
 with tempfile.TemporaryDirectory() as d:
  env=dict(os.environ,NEXUS_QUANTUM_OUTPUT=d)
  p=subprocess.run(['python3.13',str(P/'joint_seam.py'),str(a),'leading'],capture_output=True,text=True,env=env,timeout=240,check=True)
  d=Path(d);r=json.loads((d/'joint887-full-selector-receipt.json').read_text());h=sha(d/'joint887-full-selector-roundtrip.kmb');f=sha(d/'joint887-full-selector-forward.kmb')
 assert h==FULL==r['sha256'] and f==FWD==r['forward_sha256']
 rows=r['rows'];ok=(r['width']==887 and r['static_T']==19872 and r['total_lanes']==2156 and r['leading_D35_included'] is True and r['complete_decoder'] is False and all(not any(x[k] for k in ('value_errors','ancilla_errors','phase_errors')) and x['omitted_probe_detected']>0 for x in rows) and sum(x['coefficients_checked'] for x in rows)==96)
 # Actual LOOP gate must refuse this isolated component. No synthetic full official receipt.
 for slug in ('axiom-loop','science','mag-grav','non-neural-program-search','axiom-gtc'):
  if slug in repos:
   pp=Path(repos[slug]);pp=pp/'src' if slug in ('non-neural-program-search','axiom-gtc') else pp
   sys.path.insert(0,str(pp))
 from axiom_loop.quantum.official_gate import validate_receipt
 refusal=False
 try:validate_receipt('dqi',r,h)
 except ValueError:refusal=True
 return dict(passed=bool(ok and refusal),scope=scope,sources=[src],observed=r,artifact_hashes={p:sha(a/p) for p in REQUIRED},official_gate_refused=refusal,admitted=False,limitations=['Projected history predicate is sufficient, not complete; false refusals remain possible','No complete alternate key reconstruction, physical closing/gauge/scan replacement or full decoder score','Selected query cost is additive to existing prefix, not a proven whole-decoder cost reduction'])
if __name__=='__main__':
 base=P.parent/'repositories';r=run_study({p.name:str(p) for p in base.iterdir()});print(json.dumps(r,indent=2));sys.exit(0 if r['passed'] else 1)
