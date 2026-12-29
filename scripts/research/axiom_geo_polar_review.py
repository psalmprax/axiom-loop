"""Real decoder polar geometry benchmark, with exact finite search budgets."""
from pathlib import Path
import argparse,json,collections,time
from axiom_geo_native_tensor_review import load
from axiom_loop.geometry.polar_geometry import compress
from axiom_loop.geometry.charts import Basis
def main(o):
    r=list(load(o.input));cache={};wins=[];counts=collections.Counter();details=[];start=time.monotonic()
    for x in r:
        n=len(x['A']);k=(n,x['n'],tuple((a,b,w)for a,b,w,ac,bc in x['terms']))
        # Focus expensive search on the small and medium structured kernels;
        # direct dependence screen on all larger windows.
        if k not in cache:
            cap=o.left_cap if n<=24 else 0
            h=o.hyperplane_cap if n<=24 else 0
            v,m=compress(n,x['terms'],x['n'],left_cap=cap,hyperplane_cap=h)
            cache[k]=(v,m)
            details.append(dict(n=n,nout=x['n'],old=x['cost'],result=m))
            print('shape',len(cache),'n',n,'out',x['n'],'old',x['cost'],'new',len(v),'probes',m['left_trials'],flush=True)
        v,m=cache[k];counts[(x['n'],x['cost'],len(v))]+=1
        if len(v)<x['cost']:wins.append({**x,'replacement':v,'search':m})
    data=dict(windows=len(r),unique_shapes=len(cache),details=details,histogram={str(k):v for k,v in counts.items()},wins=wins,seconds=time.monotonic()-start)
    Path(o.output).write_text(json.dumps(data,indent=2)+'\n');print({k:v for k,v in data.items()if k not in ('details','wins')},'wins',len(wins))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input');p.add_argument('output');p.add_argument('--left-cap',type=int,default=1500);p.add_argument('--hyperplane-cap',type=int,default=512);main(p.parse_args())
