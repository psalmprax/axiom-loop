"""Existing-matrix profile recombinations; numerical selection, exact admitted tail."""
from pathlib import Path
import itertools,json,math,hashlib
from fractions import Fraction as F
import numpy as np
from scipy.stats import binom
from scipy.optimize import milp,Bounds,LinearConstraint
from search import ROOT,D,S,N,sha,load
def run():
    base=json.loads((D/'certificate.json').read_text());ref=json.loads((D/'refined-certificate.json').read_text());qmax=F(**ref['joint_upper'])
    q0=[F(**base['inner_pins'][b]['bound']) for b in 'xz']
    comps={}
    for r in base['tiles']:
        for c in r['components']:comps[c['tag']]=c
    ids=sorted(comps);allp=[]
    for depth in (1,2,3):
        for tags in itertools.product(ids,repeat=depth):
            n=math.prod(comps[k]['n'] for k in tags);k=math.prod(comps[k]['k'] for k in tags)
            if n>ref['inner_blocks'] or n>10*k:continue
            pp=[float(v) for v in q0]
            for tag in tags:
                c=comps[tag];pp=[float(binom.sf(c['t'],c['n'],v)) for v in pp]
            q=sum(pp)
            if q<=float(qmax):allp.append((n,k,q,tags))
    front=[]
    for x in sorted(allp):
        if not any(y[1]>=x[1] and y[2]<=x[2] for y in front):front.append(x)
    print('profiles',len(allp),'front',len(front),flush=True)
    A=np.array([[x[1]/N for x in front],[x[2]/float(qmax) for x in front]])
    best=None
    for margin in (.999,.95,.8):
        out=milp(np.array([x[0]/N for x in front]),integrality=np.ones(len(front)),bounds=Bounds(np.zeros(len(front)),np.array([math.ceil(N/x[1])+1 for x in front])),constraints=LinearConstraint(A,[1,0],[np.inf,margin]),options={'time_limit':10,'mip_rel_gap':1e-6})
        if out.x is None:continue
        counts=np.rint(out.x).astype('int64');takes=[(int(c),x) for c,x in zip(counts,front) if c]
        n=sum(c*x[0] for c,x in takes);k=sum(c*x[1] for c,x in takes)
        print(margin,n,k,takes,flush=True)
        if k<N or n>ref['inner_blocks']:continue
        # Exact outward conservative union bound per tile layer (no huge binomial exponent).
        total=F(0);proof=[]
        for count,(n,k,_,tags) in takes:
            qq=q0.copy();rr=[]
            for tag in tags:
                c=comps[tag];v=c['t']+1
                # P[>=v] <= binom(n,v)*p^v (independent child blocks).
                qq=[min(F(1),F((z.numerator*S+z.denominator-1)//z.denominator,S)) for z in [math.comb(c['n'],v)*p**v for p in qq]]
                rr.append(dict(tag=tag,n=c['n'],k=c['k'],t=c['t'],matrix_sha256=c['matrix_sha256'],decoder_sha256=c['decoder_sha256'],upper=[str(p) for p in qq]))
            total+=count*sum(qq);proof.append(dict(count=count,blocks=n,capacity=k,components=rr))
        print('exact union upper',float(total),flush=True)
        if total<=qmax:
            blocks=sum(r['count']*r['blocks'] for r in proof);capacity=sum(r['count']*r['capacity'] for r in proof)
            key=(blocks,total,capacity,proof)
            if best is None or key[:3]<best[:3]:best=key
    result=dict(passed=best is not None,screen_profiles=len(allp),frontier=len(front),reference_blocks=ref['inner_blocks'],reference_upper=str(qmax),source_certificate_sha256=sha(D/'certificate.json'),source_refined_sha256=sha(D/'refined-certificate.json'),selected=None if best is None else dict(blocks=best[0],joint_upper=str(best[1]),capacity=best[2],proof=best[3]),scope='existing certified R5 BCH code matrices recombined into ordered profiles up to three layers; numerical screening only, exact conservative independent whole-block subset-union proof for selected profiles; conditional terminal outer encoding ideal')
    (Path(__file__).parent/'expanded.json').write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':run()
