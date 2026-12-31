"""Export actual matrix JSON to native decoder input."""
import json
from pathlib import Path
D=Path(__file__).parent/'output'
for p in D.glob('*-matrix.json'):
 x=json.loads(p.read_bytes());n=x['n'];t=x['t'];k=x['k'];s=f'{n} {k} {t}\n'+' '.join(map(str,x['columns']))+'\n'
 for key in ('logical_X','logical_Z'):
  for u in x[key]:
   v=int(u,16);s+=f'{v&((1<<64)-1)} {v>>64}\n'
 p.with_name(p.name.replace('-matrix.json','-decoder.txt')).write_text(s)
