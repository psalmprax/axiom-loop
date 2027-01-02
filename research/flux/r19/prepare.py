"""Prepare immutable research baseline plus resumable R19 optimizer in a NEW destination."""
from pathlib import Path
import hashlib,zipfile,io,sys,tempfile,os
P=Path(__file__).resolve().parent
if len(sys.argv)!=2:raise SystemExit('usage: python prepare.py NEW_WORKSPACE')
dest=Path(sys.argv[1]).resolve()
if dest.exists():raise SystemExit('Destination already exists. Resume the optimizer in it; do not overwrite checkpoints.')
def sha(x):return hashlib.sha256(x).hexdigest()
def bundle(folder):
 parts=sorted(folder.glob('evidence.zip.part*'));assert parts
 b=b''.join(p.read_bytes()for p in parts);expected=(folder/'BUNDLE_SHA256.txt').read_text().split()[0]
 if sha(b)!=expected:raise ValueError('bundle checksum mismatch')
 return b
def safe_extract(b,root):
 with zipfile.ZipFile(io.BytesIO(b))as z:
  for n in z.namelist():
   p=(root/n).resolve()
   if root.resolve() not in p.parents:raise ValueError('unsafe path')
  z.extractall(root)
def verify_manifest(root,file):
 for l in file.read_text().splitlines():
  h,n=l.split('  ',1);p=(root/n).resolve()
  if root.resolve() not in p.parents or sha(p.read_bytes())!=h:raise ValueError('manifest mismatch '+n)
dest.parent.mkdir(parents=True,exist_ok=True)
with tempfile.TemporaryDirectory(dir=dest.parent)as tmp:
 root=Path(tmp)/'new';root.mkdir();safe_extract(bundle(P),root);verify_manifest(root,root/'R19/SHA256SUMS.txt')
 baseline=root/'R19/baseline';baseline.mkdir();safe_extract(bundle(P.parent/'r18'),baseline)
 # R18 source bundle manifest is rooted inside the extracted baseline.
 verify_manifest(baseline,baseline/'SHA256SUMS.txt')
 os.rename(root,dest)
print('Prepared verified R19 workspace:',dest)
print('Resume: python R19/loop/auto.py --state R19/loop/auto-v2-test/state --expect-state-sha 1b37042b2e4bdd08cdccc37a9d308cbe7490ba9d9aa25bc4f1986a3a00576a56')
