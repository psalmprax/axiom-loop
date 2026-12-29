"""Recover exact multiplication fields from real affine/CCX windows."""
import argparse,json,collections
from pathlib import Path
from axiom_loop.geometry.tensor_charts import recover_quadratic
def load(path):
    with open(path)as f:
        while True:
            l=f.readline()
            if not l:break
            a=l.split();s,e,c,d,na,nv=map(int,a[:6]);i=6;ids=list(map(int,a[i:i+d]));i+=d
            A=[int(x,2)for x in a[i:i+na]];i+=na;V=[int(x,2)for x in a[i:i+nv]];i+=nv
            if len(a)!=i:raise ValueError("chart width")
            terms=[tuple(map(int,f.readline().split()))for _ in range(c)]
            if any(len(t)!=5 for t in terms):raise ValueError("term")
            yield dict(start=s,end=e,cost=c,ids=ids,A=A,V=V,n=nv,terms=terms)
def main(inp,out):
    r=list(load(inp));cache={};wins=[];counts=collections.Counter();refusals=collections.Counter()
    for x in r:
        # identical intrinsic tensor chart has identical rank search result.
        k=(x['n'],tuple((a,b,w)for a,b,w,ac,bc in x['terms']))
        if k not in cache:cache[k]=recover_quadratic(x['terms'],x['n'])
        g,m=cache[k]
        if g is None:refusals[m.get('reason','no field')]+=1
        else:
            counts[(x['n'],x['cost'],g['rank'])]+=1
            if g['rank']<x['cost']:wins.append({**x,'replacement':g})
    outdata=dict(windows=len(r),unique_shapes=len(cache),recognized=sum(counts.values()),histogram={str(k):v for k,v in counts.items()},refusals=dict(refusals),wins=wins)
    Path(out).write_text(json.dumps(outdata,indent=2)+'\n');print({k:v for k,v in outdata.items()if k!='wins'},'wins',len(wins))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input');p.add_argument('output');a=p.parse_args();main(a.input,a.output)
