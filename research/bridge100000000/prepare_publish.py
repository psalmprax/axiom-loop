from pathlib import Path
import shutil,json,hashlib
P=Path(__file__).parent;R=P.parent/'bridge100000000-publish';E=R/'docs/evidence/axiom-bridge100000000';src=R/'research/bridge100000000';pkg=R/'axiom_loop/representation/bridge100000000'
for t in ('extension','morphisms','descent','lattice','engine','stem','integration','quantum','review'):
 d=src/t;d.mkdir(parents=True,exist_ok=True)
 for f in (P/t).iterdir():
  if f.is_file()and f.suffix in ('.md','.py','.cpp','.sh') and not f.is_symlink():shutil.copy2(f,d/f.name)
 for f in (P/t).iterdir():
  if not f.is_file()or f.is_symlink():continue
  if (f.name in ('summary.json','receipt.json','verification.json','independent-summary.json','ledger_verification.json','replay-receipt.json','normal-form-receipt.json','replay.json','residues.json','SHA256SUMS','MANIFEST.sha256','audit.json','artifact-audit.json','integrity.json')or 'PEER' in f.name or f.name.startswith('peer_')) and f.suffix not in ('.py','.md','.cpp') and f.stat().st_size<96000:shutil.copy2(f,E/(t+'-'+f.name))
for name in ['atomic_batch.py']:
 s=(P/'integration'/name).read_text()
 s=s.replace("from pathlib import Path\nfrom fractions import Fraction as F\nimport sys\nP=Path(__file__).parent\nsys.path.insert(0,str(P.parents[1]/'bridge1000000/engine'))\nimport incremental_trace as I","from fractions import Fraction as F\nfrom ..bridge1000000 import incremental_trace as I")
 (pkg/name).write_text(s)
(pkg/'__init__.py').write_text('"""Opt-in finite atomic batch contraction research; no production promotion."""\nfrom .atomic_batch import apply_batch,verify_batch,commit_batch\n')
for name in ('aggregate.py','prepare_publish.py','package.py'):
 f=P/name
 if f.exists():shutil.copy2(f,src/f.name)
for f in (P/'quantum').glob('*-receipt.json'):shutil.copy2(f,E/f.name)
for f in (P/'integration').glob('*-receipt.json'):
 x=json.loads(f.read_text());summary={k:v for k,v in x.items()if k not in ('rows',)}
 if f.name=='model-inference-receipt.json':
  summary['arms']=[{**a,'batch_edit_replay':{k:v for k,v in a['batch_edit_replay'].items()if k!='rows'}}for a in x['arms']]
 (E/f.name).write_text(json.dumps(summary,indent=2)+'\n')
for name in ['aggregate-summary.json','archive-manifest.json']:
 f=P/name
 if f.exists():shutil.copy2(f,E/name)
shutil.copy2(P/'README.md',R/'docs/AXIOM_PARTIAL_BRIDGE_SWARM100000000.md')
