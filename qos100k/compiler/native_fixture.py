"""Convert canonical JSON gzip circuits to a compact native replay fixture.
Only original ordered gates are emitted; direct row oracle is separate.
"""
import argparse,gzip,json,hashlib,struct
from pathlib import Path
D=Path(__file__).parent
p=argparse.ArgumentParser();p.add_argument('tag',choices=['primary','heldout']);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
old=json.loads((D/'output'/f'{a.tag}-receipt.json').read_text());v2=json.loads((D/'output'/f'{a.tag}-v2-receipt.json').read_text())
labels=[('source',f'{a.tag}-source',old['artifacts']['source']['sha256_canonical']),('strong',f'{a.tag}-strong',old['artifacts']['strong']['sha256_canonical']),('v1',f'{a.tag}-optimized',old['artifacts']['optimized']['sha256_canonical']),('v2',f'{a.tag}-v2-optimized',v2['v2_sha256'])]
for label,file,pin in labels:
 with gzip.open(D/'output'/f'{file}.json.gz','rb')as f:raw=f.read()
 assert hashlib.sha256(raw).hexdigest()==pin;c=json.loads(raw);del raw;assert c['qubits']==100000
 with (a.out/f'{label}.bin').open('wb')as f:
  f.write(struct.pack('<II',c['qubits'],len(c['gates'])))
  for g in c['gates']:
   assert g[0]in ('CX','CCX');f.write(struct.pack('<IIII',0 if g[0]=='CX'else 1,g[1],g[2],0 if g[0]=='CX'else g[3]))
blocks=json.loads((D/'output'/f'{a.tag}-blocks.json').read_text())
with (a.out/'oracle.bin').open('wb')as f:
 f.write(struct.pack('<II',100000,len(blocks)))
 for b in blocks:
  f.write(struct.pack('<II',b['control'],len(b['rows'])))
  for row,y in zip(b['rows'],b['outputs']):
   I=[x for j,x in enumerate(b['inputs'])if row>>j&1];f.write(struct.pack('<II',y,len(I)));f.write(struct.pack('<'+'I'*len(I),*I))
