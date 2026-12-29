"""Rebuild the public DQI intermediate with semantic INFO_TAGs for profiling.
Use a copy of the Apache-2.0 public generator kit; never change its archive or
label the experimental wider alternative as its byte-identical final member.
The original kit intentionally returns nonzero for raw-only builds (final
retained member is absent); inspect its recorded child exit status and stderr.
"""
from pathlib import Path
import argparse,shutil,subprocess,json,hashlib,zipfile
SHA='9fe082e0d22e3b95b802b0c0ba548c6798ebd869cff503446af2fb82ea11148e'
ENTRY='repo/runs/20261119T035200Z-dqi-split-finish/jet_terminal17_kit/frozen_entry.py'
def main():
 p=argparse.ArgumentParser();p.add_argument('archive',type=Path);p.add_argument('official',type=Path);p.add_argument('workspace',type=Path);p.add_argument('--python',default='/usr/bin/python3.13');p.add_argument('--cpu',default='2');p.add_argument('--cap',type=int,choices=[889,900],default=889);a=p.parse_args();assert hashlib.file_digest(a.archive.open('rb'),'sha256').hexdigest()==SHA
 a.workspace.mkdir(parents=True,exist_ok=False)
 with zipfile.ZipFile(a.archive) as z:
  for n in z.namelist():
   if n.startswith('generators/dqi/') and '..' not in Path(n).parts:z.extract(n,a.workspace)
 kit=a.workspace/'generators/dqi';entry=kit/ENTRY;s=entry.read_text();assert s.count("--fuse-phase'.split()") == 1
 s=s.replace("--fuse-phase'.split()","--fuse-phase --raw-only --profile"+(' --cap 900'if a.cap==900 else '')+"'.split()")
 if a.cap==900:
  anchor="source=frozen/'runs/20261119T035200Z-dqi-split-finish/terminal_jet_latest.py'";assert s.count(anchor)==1
  s=s.replace(anchor,"""patch=frozen/'runs/20261117T214100Z-dqi-direct-bezout/run_narrow.py'
txt=patch.read_text();assert 'choices=[878,884,888,889]' in txt
patch.write_text(txt.replace('choices=[878,884,888,889]','choices=[878,884,888,889,900]'))
"""+anchor)
 entry.write_text(s);out=a.workspace/'built';r=subprocess.run([a.python,str(kit/'rebuild.py'),'--official',str(a.official),'--python',a.python,'--out',str(out),'--cpu',a.cpu,'--no-sandbox']);print('outer return',r.returncode)
 receipt=json.loads((out/'rebuild.json').read_text());print('child exit',receipt['exit_code']);assert receipt['exit_code']==0 and (out/'build/full.kmb').exists();print('check all generator stderr assertions independently')
if __name__=='__main__':main()
