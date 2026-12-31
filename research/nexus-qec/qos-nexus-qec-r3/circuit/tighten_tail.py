"""Exact k-step tail contraction for paired bound, using dominating R2 singles."""
from pathlib import Path
from fractions import Fraction
import argparse,hashlib,json,time
import numpy as np
S=10**9;A=10**30
def h(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(pair,graph,K=16):
    t=time.perf_counter();p=json.loads(Path(pair).read_text());g=json.loads(Path(graph).read_text())
    assert p['passed'] and p['r2_graph_sha256']==h(graph) and p['steps']%2==0 and K>=1
    e=g['graph'];n=g['vertices'];u=np.array([v for a in e for v in a[:2]],np.int64);v=u.reshape(-1,2)[:,::-1].ravel()
    w=np.repeat(np.array([a[-1] for a in e],object),2);rev=np.arange(len(u))^1
    norm=np.full(len(u),A,dtype=object);norms=[]
    for j in range(K):
        z=norm*w;sums=np.zeros(n,dtype=object);np.add.at(sums,u,z)
        terms=sums[v]-z[rev];assert min(terms)>=0
        norm=(terms+S-1)//S;norms.append(Fraction(int(max(norm)),A))
    assert 0<norms[-1]<1
    # Previous tail = frontier * r/(1-r); recover exact frontier mass.
    old_r=Fraction(p['single_row_norm_upper']);frontier=Fraction(p['tail_upper'])*(1-old_r)/old_r
    factor=sum(norms)/(1-norms[-1])
    tail=frontier*factor;old_tail=Fraction(p['tail_upper'])
    upper=Fraction(p['finite_upper'])+min(tail,old_tail)
    assert upper<=Fraction(p['per_memory_upper'])
    return {'passed':True,'basis':p['basis'],'distance':p['distance'],'pair_sha256':h(pair),'graph_sha256':h(graph),
            'k':K,'exact_upper_norms':[str(x) for x in norms],'tail_factor_upper':str(factor),'old_tail_upper':str(old_tail),'tight_tail_upper':str(tail),
            'per_memory_upper':str(upper),'per_memory_upper_float_display':float(upper),'target_5e_minus_21_pass':upper<Fraction(5,10**21),
            'scope':'exact multistep nonbacktracking tail, dominating R2 single factors; same projected decoder and circuit model as paired finite sum',
            'wall_seconds':time.perf_counter()-t}
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('pair',type=Path);p.add_argument('graph',type=Path);p.add_argument('--out',type=Path,required=True);p.add_argument('--k',type=int,default=16)
 a=p.parse_args();r=run(a.pair,a.graph,a.k);a.out.write_text(json.dumps(r,sort_keys=True,indent=2));print(json.dumps(r,sort_keys=True))
