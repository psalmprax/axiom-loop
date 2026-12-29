"""Review full source chart census with exact independently checked normal forms."""
from pathlib import Path
import argparse,json,collections
from axiom_loop.geometry.normal_forms import normal_form
def parse(path):
    for l in Path(path).read_text().splitlines():
        a=l.split();s,e,c,n,d=map(int,a[:5]);k=5;ids=list(map(int,a[k:k+d]));k+=d
        rows=[int(x,2)for x in a[k:k+n]];k+=n
        t=int(a[k]);k+=1;dirs=[int(x,2)for x in a[k:k+t]];k+=t
        phase=int(a[k]);p=tuple(map(int,a[k+1:]))
        if len(p)!=1<<n:raise ValueError("chart width")
        yield dict(start=s,end=e,cost=c,n=n,ids=ids,rows=rows,dirs=dirs,phase=phase,permutation=p)
def main(inp,out):
    allrows=list(parse(inp));cache={};wins=[];counts=collections.Counter()
    for r in allrows:
        key=(r['n'],r['permutation'],r['phase'],r['cost'])
        if key not in cache:cache[key]=normal_form(*key)
        best=cache[key];counts[(r['n'],best['cost'] if best else r['cost'])]+=1
        if best:wins.append({**r,**best,'old_cost':r['cost']})
    data=dict(windows=len(allrows),unique_shapes=len(cache),admitted=len(wins),cost_histogram={str(k):v for k,v in counts.items()},wins=wins)
    Path(out).write_text(json.dumps(data,indent=2)+'\n');print({k:v for k,v in data.items() if k!='wins'})
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input');p.add_argument('output');a=p.parse_args();main(a.input,a.output)
