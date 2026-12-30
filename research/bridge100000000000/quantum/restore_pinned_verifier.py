"""Restore local private authorized verifier kit and both frozen candidate gz files.
No network or Kaggle credentials; fail closed on every pinned hash.
"""
from pathlib import Path
import argparse,zipfile,gzip,hashlib,shutil,json
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
KIT='AXIOM-VQCC-Pinned-Official-Verifier-Kit.zip'
PIN='40c229d252813a22e9b7bc73294ba482c1c693e4925ffed664f2b50467cb6538'
C={
 'geo':('AXIOM-R39plus-GEO-Swarm100-900Q.kmb.gz','fc6a3a811ce1bd2c8fc9cba7b99961da3a16b3fcf2e1441d549493e15c6c66d5','b39c833126cf8720670580f1174e474476265211b7b06cf83c9224a687817d09'),
 'bridge':('AXIOM-R39plus-Bridge-Swarm100-900Q.kmb.gz','40ccf534065508a15a9fb24f542fb26f462e68ac2140be195fcff788382b2f93','817e7444ee34985cc4ff65a7813fa8b4b5c1353435be1a239d072a0ed9aede1d')}
def main():
 ap=argparse.ArgumentParser();ap.add_argument('input_folder',type=Path);ap.add_argument('out',type=Path);a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 kit=a.input_folder/KIT;assert sha(kit)==PIN,'kit SHA mismatch'
 with zipfile.ZipFile(kit)as z:
  assert all(not n.startswith('/')and '..' not in Path(n).parts for n in z.namelist());z.extractall(a.out)
 m=json.loads((a.out/'kit-manifest.json').read_text())
 assert m['source_archive_sha256']=='908ed2e587ca4ed500ddac7b6da4b473af3c8779c983d5022de620b357791a30'
 for path,h in m['files'].items():assert sha(a.out/path)==h,path
 for name,(f,z,h) in C.items():
  src=a.input_folder/f;assert sha(src)==z
  dst=a.out/(name+'.kmb')
  if dst.exists()and sha(dst)==h:continue
  tmp=dst.with_suffix('.kmb.tmp')
  with gzip.open(src,'rb')as inp,tmp.open('wb')as out:shutil.copyfileobj(inp,out,1<<20)
  assert sha(tmp)==h;tmp.replace(dst)
 print('Pinned official verifier kit and both frozen candidates verified.')
if __name__=='__main__':main()
