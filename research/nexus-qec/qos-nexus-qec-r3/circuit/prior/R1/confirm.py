"""Fresh disjoint seed confirmation of d5/d7 and higher-distance d13."""
import argparse,json
from pathlib import Path
from circuit_noise import run,ALPHA,PAIRED_ALPHA
PLAN=[(5,1000000),(7,500000),(13,200000)]
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--basis',choices=['x','z'],required=True);p.add_argument('--out',type=Path,required=True)
 a=p.parse_args();rows=[]
 for i,(d,n) in enumerate(PLAN):
  r=run('gate-idle',a.basis,d,n,20270101190707+i+(100 if a.basis=='z' else 0))
  rows.append(r);a.out.write_text(json.dumps({'scope':'fresh independent confirmation on same circuit/noise and separately chosen seed; conservative original 24-arm upper-alpha and 12-panel paired-alpha retained','rows':rows},sort_keys=True,indent=2));print(json.dumps(r,sort_keys=True),flush=True)
