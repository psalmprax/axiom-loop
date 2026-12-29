import argparse,json
from pathlib import Path
from axiom_geo_native_tensor_review import load
from axiom_loop.geometry.polar_escape import escape
def main(o):
    r=list(load(o.input));cache={};wins=[];rows=[]
    for x in r:
        n=len(x['A']);k=(n,x['n'],tuple((a,b,w)for a,b,w,ac,bc in x['terms']))
        # Focus exact outside search on small non-field arithmetic cells.
        if n>16 or x['cost']>20 or x['cost']==15 and n==12:continue
        if k not in cache:
            c,m=escape(n,x['terms'],x['n'],pair_cap=o.pair_cap,candidate_cap=o.candidate_cap)
            cache[k]=(c,m);rows.append(m);print(m,flush=True)
        c,m=cache[k]
        if c:wins.append({**x,'replacement':c,'search':m})
    data=dict(shapes=len(cache),details=rows,wins=wins);Path(o.output).write_text(json.dumps(data,indent=2)+'\n');print('wins',len(wins))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input');p.add_argument('output');p.add_argument('--pair-cap',type=int,default=180000);p.add_argument('--candidate-cap',type=int,default=250000);main(p.parse_args())
