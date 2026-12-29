"""Reproduce the deterministic nonoverlapping maximum-coverage gap plan."""
import argparse,bisect,json
from pathlib import Path

def select(row,sy):
    p={}
    for v,id,q,a,b,aa,bb in row:
        p[a,b,q]=(v,id,q,a,b,[x for x in aa if x!=q],[x for x in bb if x!=q],"row")
    for v,id,q,a,b,aa,bb in sy:
        k=(a,b,q);r=(v,id,q,a,b,aa,bb,"symbolic")
        if k not in p or len(aa)+len(bb)<len(p[k][5])+len(p[k][6]):p[k]=r
    rows=sorted(p.values(),key=lambda x:x[4]);ends=[r[4] for r in rows];best=[(0,0,[])]
    for i,r in enumerate(rows):
        k=bisect.bisect_right(ends,r[3],0,i);old=best[k]
        new=(old[0]+r[0],old[1]-len(r[5])-len(r[6]),old[2]+[r])
        best.append(max(best[-1],new,key=lambda x:x[:2]))
    return best[-1][2]

if __name__=="__main__":
    p=argparse.ArgumentParser()
    for n in ("row","symbolic","out"):p.add_argument(n,type=Path)
    a=p.parse_args();d=select(json.loads(a.row.read_text()),json.loads(a.symbolic.read_text()));a.out.write_text(json.dumps(d,indent=2))
