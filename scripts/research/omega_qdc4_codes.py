"""Search exact distance-3 graph code orientations and compare equal-budget
standard code orientations under an explicit noise channel. Development only.
"""
import argparse,json,random
from pathlib import Path
from apedp_dyn.omega_qdc_decode import verify_decoder
from scientia_x.omega_qdc_orientation import orientation_candidates
from axiom_loop.research.omega_qdc_scalable import discover_code

def pauli(s):
    n=len(s);return sum((int(a in 'XY')<<i)|(int(a in 'ZY')<<(n+i)) for i,a in enumerate(s))
def std(n):
    if n==5:return [pauli(x) for x in ('XZZXI','IXZZX','XIXZZ','ZXIXZ')],pauli('XXXXX'),pauli('ZZZZZ')
    if n==7:
        rows=[0b0001111,0b0110011,0b1010101]
        return rows+[r<<7 for r in rows],127,127<<7
    if n==6:
        r,x,z=std(5);ext=lambda a:(a&31)|((a>>5)<<6)
        return [ext(a) for a in r]+[1<<11],ext(x),ext(z)
    raise ValueError('standard')
def graph_pair(c):
    n=c['n'];p=c['logical_wire'];adj=0
    for a,b in c['edges']:
        if a==p:adj|=1<<b
        if b==p:adj|=1<<a
    return c['checks'],c['word']<<n,(1<<p)|(adj<<n)
def search(n,base,channel,budget,seed):
    best=None;rows=[]
    for i,(tag,c) in enumerate(base):
        for cand in orientation_candidates(n,*c,seed=seed+i,budget=max(1,budget//len(base))):
            a=verify_decoder(n,cand['checks'],cand['lx'],cand['lz'],channel)
            r={'tag':tag,**cand,'certificate':a};rows.append(r)
            if best is None or a['failure']<best['certificate']['failure']:best=r
    return best,rows
def study():
    channel=[9850,20,120,10];controls=[[9850,50,50,50],[9850,120,20,10]];res=[]
    for n in (5,6,7):
        code=discover_code(n,seed=20261227+n,budget=4096);pool=code['candidates'];rng=random.Random(n);rng.shuffle(pool);pool=pool[:24]
        # n=6 padded known code, n=5 perfect code, n=7 Steane comparator.
        baseline=std(n);b,br=search(n,[('standard',baseline)],channel,384,n)
        g,gr=search(n,[(f'graph-{i}',graph_pair(c)) for i,c in enumerate(pool)],channel,384,n)
        for q in (b,g):
            cert=q['certificate'];other=verify_decoder(n,q['checks'],q['lx'],q['lz'],channel,exhaustive=True)
            if cert!=other:raise ValueError('decoder independent enumeration mismatch')
            q['controls']=[verify_decoder(n,q['checks'],q['lx'],q['lz'],c) for c in controls]
        original=verify_decoder(n,*baseline,channel)
        print(n,'standard',original['failure'],'oriented',b['certificate']['failure'],'graph',g['certificate']['failure'],len(br),len(gr),flush=True)
        res.append({'n':n,'graph_search_trials':code['trials'],'verified_graphs':code['certified'],'original_standard':original,'baseline':b,'graph':g,'baseline_attempts':len(br),'graph_attempts':len(gr),'baseline_rows':br,'graph_rows':gr})
    return {'channel_IXZY':channel,'controls':controls,'rows':res}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('out',type=Path);a=p.parse_args();a.out.write_text(json.dumps(study(),separators=(',',':'))+'\n')
