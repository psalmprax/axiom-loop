from pathlib import Path
import json,zipfile,hashlib
P=Path(__file__).parent
def sha(f):
 with f.open('rb') as r:return hashlib.file_digest(r,'sha256').hexdigest()
tracks=['extension','morphisms','descent','lattice','engine','stem','integration','quantum','review']
files=[P/name for name in ('README.md','aggregate.py','aggregate-summary.json','package.py','prepare_publish.py')]
for t in tracks:
 for f in (P/t).iterdir():
  if not f.is_file()or f.is_symlink():continue
  if f.suffix not in ('.py','.cpp','.sh','.md','.json','.jsonl','.tsv','.bin','.sha256','.txt','.log') and f.name!='SHA256SUMS':continue
  if f.name.startswith(('smoke','prelim')) or f.name.endswith('.tmp'):continue
  # The root aggregate ledger is regenerated from the original sixteen family ledgers.
  if f.name=='audit-blocks.jsonl':files.append(f);continue
  # No duplicate temporary raw C++ outputs or trial binaries.
  files.append(f)
files=sorted(set(files))
assert all(f.is_file() for f in files)
manifest={'files':[{'name':str(f.relative_to(P)),'sha256':sha(f),'bytes':f.stat().st_size}for f in files],
'prior_dependencies':[
'AXIOM-Partial-Bridge-Swarm1000000-Research.zip (SHA256 97dee48cd6d4a167ceaf66cd3eaf7ece63206759126bbc535578064695bc69b3), prior finite semantic engine, original model and QEC receipts',
'AXIOM-HYBRID-COMPILER-LLM-R11-verified-checkpoint.zip (SHA256 e92397d85a1415a004bc8aefb37fd57c3d8bb947a078d3ac2c336b9f04096166), source weights and pinned corpus for older actual model tests',
'Earlier Swarm1000, Swarm10000 and Swarm100000 research archives contain the prior case streams, pinned source references and exact native binary environment. Native binaries remain immutable and are not duplicated in this archive.'
]}
(P/'archive-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');files.append(P/'archive-manifest.json')
dst=P.parent/'AXIOM-Partial-Bridge-Swarm100000000-Research.zip'
with zipfile.ZipFile(dst,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=5,allowZip64=True)as z:
 for f in files:z.write(f,str(f.relative_to(P)))
with zipfile.ZipFile(dst)as z:assert z.testzip() is None
print(dst.name,dst.stat().st_size,sha(dst),flush=True)
