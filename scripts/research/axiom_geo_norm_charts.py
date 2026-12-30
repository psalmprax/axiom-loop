"""Alternative exact GF8 multiplication coordinate charts for inverse norm."""
import json,subprocess,argparse
from pathlib import Path
from axiom_loop.geometry.charts import Certificate,tables,verify,Basis
from axiom_geo_norm_inverse import mul,inv,target,write
from concurrent.futures import ThreadPoolExecutor

def make_chart(alpha,beta,shift,delta=5):
    # x=(a+shift*b)+b*(theta+shift); original norm invariant.
    dp=delta^mul(shift,shift)^shift
    def a_prime(x):return (x&7)^mul(shift,x>>3)
    def mask(fun):return sum(int(bool(fun(1<<j)))<<(j+1)for j in range(6))
    terms=((1,7),(2,5),(4,1),(3,2),(5,4),(6,3))
    gates=[];forms=[0]*3
    for i,(m,w) in enumerate(terms):
        a=mask(lambda x:(mul(alpha,a_prime(x))&m).bit_count()%2)
        b=mask(lambda x:(mul(beta,x>>3)&m).bit_count()%2)
        gates.append((a,b));w=mul(inv(mul(alpha,beta)),w)
        for j in range(3):
            if w>>j&1:forms[j]^=1<<(7+i)
    for i in range(6):
        x=1<<i;a=a_prime(x);b=x>>3;v=mul(a,a)^mul(dp,mul(b,b))
        for j in range(3):
            if v>>j&1:forms[j]^=1<<(1+i)
    anf=[inv(x)for x in range(8)]
    for j in range(3):
        for i in range(8):
            if i>>j&1:anf[i]^=anf[i^(1<<j)]
    outs=[0]*3
    for m,w in enumerate(anf):
        if not w:continue
        pos=[j for j in range(3)if m>>j&1]
        if len(pos)==1:x=forms[pos[0]]
        else:
            assert len(pos)==2;x=1<<(7+len(gates));gates.append((forms[pos[0]],forms[pos[1]]))
        for j in range(3):
            if w>>j&1:outs[j]^=x
    c=Certificate(6,tuple(gates),tuple(outs));assert verify(c,target(delta))
    return c
def run(exe,out):
    out.mkdir(parents=True,exist_ok=True);charts={};total=0
    for shift in range(8):
        for a in range(1,8):
            for b in range(1,8):
                c=make_chart(a,b,shift);values,_=tables(c);key=Basis(values).key()
                total+=1
                if key not in charts:charts[key]=(a,b,shift,c)
    print('charts',total,'unique',len(charts),flush=True)
    work=[]
    for i,(a,b,shift,c) in enumerate(charts.values()):
        p=out/f'chart{i:03}.txt';write(c,p);work.append((i,a,b,shift,p))
    def process(t):
        i,a,b,shift,p=t;q=out/f'chart{i:03}.json'
        r=subprocess.run([str(exe),str(p),str(q),'65536','63','widthprefer'],capture_output=True,check=True)
        d=json.loads(q.read_text());return dict(chart=i,alpha=a,beta=b,shift=shift,hyperplanes=d['actual_tested'],probes=d['probes'],exact_stalls=d['exact_stalls'],final_and=d['final_and'],final=d['final'])
    result=[]
    with ThreadPoolExecutor(max_workers=4)as pool:
        for i,r in enumerate(pool.map(process,work)):
            result.append(r)
            if r['final_and']<9:print('FOUND',r,flush=True)
            if i%20==0:print('progress',i,flush=True)
    (out/'summary.json').write_text(json.dumps(dict(total_charts=total,distinct=len(charts),results=result),indent=2)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('exe',type=Path);p.add_argument('out',type=Path);a=p.parse_args();run(a.exe,a.out)
