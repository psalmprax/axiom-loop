from pathlib import Path
import json,zipfile,hashlib
P=Path(__file__).parent
def sha(f):
 with f.open('rb') as r:return hashlib.file_digest(r,'sha256').hexdigest()
tracks=['extension','morphisms','descent','lattice','engine','stem','integration','quantum','review']
files=[P/name for name in ('README.md','aggregate.py','aggregate-summary.json','package.py','prepare_publish.py')]
for t in tracks:
 if not (P/t).is_dir():continue
 for f in (P/t).iterdir():
  if not f.is_file()or f.is_symlink():continue
  if f.suffix not in ('.py','.cpp','.sh','.md','.json','.jsonl','.tsv','.bin','.sha256','.txt','.log') and 'SHA256SUMS' not in f.name:continue
  if f.name.startswith(('smoke','prelim')) or f.name.endswith('.tmp'):continue
  files.append(f)
files=sorted(set(files))
assert all(f.is_file()for f in files)
manifest={'files':[{'name':str(f.relative_to(P)),'sha256':sha(f),'bytes':f.stat().st_size}for f in files],
'prior_dependencies':[
'AXIOM-Partial-Bridge-Swarm100000000-Research.zip SHA256 3e9a735d9b54a8831e5c6b03aa68f6fb5e268d2b2a5038fb2163243c78f46daf (prior code, 100M-case materials)',
'AXIOM-Partial-Bridge-Swarm1000000-Proofs.zip SHA256 4d3560754d7e06a71612b9346286a3dd23120d3ed2853cf17456621e574a1e43 (prior finite semiring and peer proofs)',
'AXIOM-Partial-Bridge-Swarm100000-Proofs.zip SHA256 47037cdbd40649cde948438f6ce43e75146a0b0c9dda7de416d4398074841248 (prior pinned proofs)',
'AXIOM-Partial-Bridge-Swarm1000-Research.zip SHA256 a6f24d36be559976c73e0bf35b5e2820f7cdcada749c4e030c57f9bb2ebcedf7 (pinned five-repo source references)',
'AXIOM-HYBRID-COMPILER-LLM-R11-verified-checkpoint.zip SHA256 e92397d85a1415a004bc8aefb37fd57c3d8bb947a078d3ac2c336b9f04096166 (older frozen model weights and corpus)',
'AXIOM-R39plus-Swarm100-Validation.zip SHA256 22441ce2bb9e6c7c488ad89a2f74ce068e6cbde3e521b25891be28d67ffc49be (window literals and readback ABI code)',
'Authorized frozen GEO and Bridge Swarm100 KMB.gz binaries stored separately; raw SHA identities in native-readback receipt. Official simulator/verifier not restored.']
}
(P/'archive-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');files.append(P/'archive-manifest.json')
dst=P.parent/'AXIOM-Partial-Bridge-Swarm100000000000-Research.zip'
with zipfile.ZipFile(dst,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=5,allowZip64=True)as z:
 for f in files:z.write(f,str(f.relative_to(P)))
with zipfile.ZipFile(dst)as z:assert z.testzip() is None
print(dst.name,dst.stat().st_size,sha(dst),flush=True)
