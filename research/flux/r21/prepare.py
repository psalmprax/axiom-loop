"""Prepare verified R19/R20/R21 workspace with the latest exact frontier state."""
from pathlib import Path
import hashlib,zipfile,io,sys,tempfile,os,subprocess
P=Path(__file__).resolve().parent
if len(sys.argv)!=2:raise SystemExit('usage: python prepare.py NEW_WORKSPACE')
dest=Path(sys.argv[1]).resolve()
if dest.exists():raise SystemExit('Destination already exists. Resume instead of overwriting checkpoints.')
def sha(x):return hashlib.sha256(x).hexdigest()
b=b''.join(p.read_bytes()for p in sorted(P.glob('evidence.zip.part*')));assert sha(b)==(P/'BUNDLE_SHA256.txt').read_text().split()[0]
dest.parent.mkdir(parents=True,exist_ok=True)
with tempfile.TemporaryDirectory(dir=dest.parent)as tmp:
 root=Path(tmp)/'new';subprocess.run([sys.executable,str(P.parent/'r20/prepare.py'),str(root)],check=True)
 with zipfile.ZipFile(io.BytesIO(b))as z:
  for n in z.namelist():
   p=(root/n).resolve()
   if root.resolve() not in p.parents or not n.startswith('R21/'):raise ValueError('unsafe path')
  z.extractall(root)
 for l in (root/'R21/SHA256SUMS.txt').read_text().splitlines():
  h,n=l.split('  ',1);p=(root/n).resolve()
  if root.resolve() not in p.parents or sha(p.read_bytes())!=h:raise ValueError('manifest mismatch '+n)
 os.rename(root,dest)
print('Prepared R21:',dest)
print('Resume: python R20/loop/frontier.py --state R21/portfolio/resumed --expect-state-sha 32f141d93e4e163690ac091a9e1e1f7947f5bd7b3584e69123d91f6bd66627d3')
