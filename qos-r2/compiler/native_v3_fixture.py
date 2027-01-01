"""Rebind exact selected V3 circuit to immutable source template, preserving native gate order."""
import gzip,json,hashlib,struct,shutil
from pathlib import Path
D=Path(__file__).parent
for tag in ['primary','heldout']:
 d=D/f'native-{tag}';d.mkdir(exist_ok=True)
 src=D.parent.parent/'qos100k'/'compiler'/f'native-{tag}'
 for fn in ['source.bin','strong.bin','v2.bin','oracle.bin']:
  shutil.copyfile(src/fn,d/fn)
 r=json.loads((D/'output'/f'{tag}-v3-receipt.json').read_text())
 with gzip.open(D/'output'/f'{tag}-v3-optimized.json.gz','rb')as f:raw=f.read()
 assert hashlib.sha256(raw).hexdigest()==r['v3_sha256']
 c=json.loads(raw);assert c['qubits']==100000
 with (d/'v3.bin').open('wb')as f:
  f.write(struct.pack('<II',c['qubits'],len(c['gates'])))
  for g in c['gates']:
   assert g[0]in ('CX','CCX');f.write(struct.pack('<IIII',0 if g[0]=='CX'else 1,g[1],g[2],0 if g[0]=='CX'else g[3]))
