from pathlib import Path
import shutil,json
P=Path(__file__).parent;R=P.parent/'bridge100000000000-publish';E=R/'docs/evidence/axiom-bridge100000000000';src=R/'research/bridge100000000000';pkg=R/'axiom_loop/representation/bridge100000000000'
for t in ('extension','morphisms','descent','lattice','engine','stem','integration','quantum','review'):
 if not (P/t).is_dir():continue
 d=src/t;d.mkdir(parents=True,exist_ok=True)
 for f in (P/t).iterdir():
  if f.is_file()and f.suffix in ('.md','.py','.cpp','.sh') and not f.is_symlink():shutil.copy2(f,d/f.name)
 for f in (P/t).iterdir():
  if not f.is_file()or f.is_symlink():continue
  if (f.name in ('summary.json','receipt.json','verification.json','independent-summary.json','coverage.json','spot.json','analytical-coverage.json','general-summary.json','audit.json','integrity.json','analytic-certificate.json','SHA256SUMS','MANIFEST.sha256','residues.json')or 'PEER' in f.name or f.name.startswith(('peer_','peer-'))) and f.suffix not in ('.py','.md','.cpp','.sh') and f.stat().st_size<96000:shutil.copy2(f,E/(t+'-'+f.name))
for name in ['structural_replan.py']:
 shutil.copy2(P/'engine'/name,pkg/name)
(pkg/'__init__.py').write_text('"""Opt-in finite structural semiring replan research; no production promotion."""\nfrom .structural_replan import prepare,validate,update,verify_update,commit,direct_oracle\n')
for name in ('aggregate.py','prepare_publish.py','package.py'):
 f=P/name
 if f.exists():shutil.copy2(f,src/f.name)
for f in (P/'quantum').glob('*-receipt.json'):
 x=json.loads(f.read_text());summary={k:v for k,v in x.items()if k!='rows'}
 summary['rows']={k:{a:b for a,b in v.items()if a!='window_rows'}for k,v in x.get('rows',{}).items()}
 (E/f.name).write_text(json.dumps(summary,indent=2)+'\n')
for f in (P/'integration').glob('*-receipt.json'):
 x=json.loads(f.read_text());summary={k:v for k,v in x.items()if k!='rows'}
 if 'arms' in x:summary['arms']=[{a:b for a,b in arm.items()if a!='rows'}for arm in x['arms']]
 (E/f.name).write_text(json.dumps(summary,indent=2)+'\n')
for name in ['aggregate-summary.json','archive-manifest.json']:
 f=P/name
 if f.exists():shutil.copy2(f,E/name)
shutil.copy2(P/'README.md',R/'docs/AXIOM_PARTIAL_BRIDGE_SWARM100000000000.md')
