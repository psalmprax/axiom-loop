"""Construct exact inverse-tail boundary probe rows from pinned source blocks."""
import sys,json,argparse
from pathlib import Path
parser=argparse.ArgumentParser();parser.add_argument('root',type=Path);parser.add_argument('output',type=Path);args=parser.parse_args()
root=args.root.resolve();sys.path.insert(0,str(root/'r7'))
from dqi_region_anf import extract
from affine_bilinear import identify
r=json.load(open(root/'r7'/'dqi-region-anf.json'))['regions']
out=[];mdata=[]
for s,e,_,g in extract(root/'r2'/'dqi-optimized.kmb',[(x['start'],x['end']) for x in r]):
 try:z=identify(g)
 except OverflowError:continue
 if z is None:continue
 m,old,tail,qs,v=z
 n=m['degree'];rows={q:({q},0) for q in qs}
 for op,q in reversed(tail):
  if op==17:
   a,b=rows[q[0]];rows[q[0]]=a,b^1
  elif op==33:
   a,b=rows[q[1]];c,d=rows[q[0]];rows[q[1]]=a^c,b^d
  elif op==34:rows[q[0]],rows[q[1]]=rows[q[1]],rows[q[0]]
 for q in m['t']:
  a,b=rows[q];out.append(f"{e} {s} {q} {b} {len(a)} "+' '.join(map(str,sorted(a))))
 mdata.append({'start':s,'end':e,'model':m,'tail':tail})
open(args.output,'w').write('\n'.join(out)+'\n')
json.dump(mdata,open(args.output.with_suffix('.models.json'),'w'))
print('probes',len(out),'regions',len(mdata))
