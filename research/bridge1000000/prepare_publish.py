from pathlib import Path
import shutil,json,hashlib
P=Path(__file__).parent;R=P.parent/'bridge1000000-publish';E=R/'docs/evidence/axiom-bridge1000000';research=R/'research/bridge1000000';pkg=R/'axiom_loop/representation/bridge1000000'
for t in ('extension','morphisms','descent','lattice','engine','stem','integration','quantum'):
 d=research/t;d.mkdir(parents=True,exist_ok=True)
 for f in (P/t).iterdir():
  if f.is_file()and f.suffix in ('.md','.py') and not f.is_symlink():shutil.copy2(f,d/f.name)
 for pat in ('summary.json','receipt.json','verification.json','independent-summary.json','controls.json','graph-glue-receipt.json','prior208.json','peer_morphism.json','peer_quartic.json','SHA256SUMS','MANIFEST.sha256'):
  f=P/t/pat
  if f.exists()and f.stat().st_size<100000:shutil.copy2(f,E/(t+'-'+f.name))
for name in ['base_local_trace.py','incremental_trace.py']:
 s=(P/'engine'/name).read_text().replace('import base_local_trace as L','from . import base_local_trace as L').replace('from base_local_trace import','from .base_local_trace import')
 (pkg/name).write_text(s)
(pkg/'__init__.py').write_text('"""Opt-in finite incremental contraction research; no production promotion."""\nfrom .incremental_trace import prepare,validate_cache,apply_update,verify_transition,commit_update\n')
for f in [P/'aggregate.py',P/'prepare_publish.py']:
 shutil.copy2(f,research/f.name)
for f in (P/'quantum').glob('*-receipt.json'):shutil.copy2(f,E/f.name)
for f in (P/'integration').glob('*-receipt.json'):
 x=json.loads(f.read_text());summary={k:v for k,v in x.items()if k not in ('rows','model_rows','gtc_incremental','cases','trials','examples')}
 if f.name=='qec-receipt.json':summary['cases']=x['cases']
 if f.name=='incremental-receipt.json':summary['gtc_incremental_count']=len(x['gtc_incremental'])
 if f.name=='density-receipt.json':summary={k:v for k,v in x.items()if not isinstance(v,list)}
 (E/f.name).write_text(json.dumps(summary,indent=2)+'\n')
for f in (P/'integration').glob('PEER*.md'):shutil.copy2(f,research/'integration'/f.name)
for name in ['aggregate-summary.json','archive-manifest.json']:
 f=P/name
 if f.exists():shutil.copy2(f,E/name)
