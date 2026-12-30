"""Finite uncertainty-vertex robust X-only repetition recovery; exact synthetic model."""
import json,itertools,random
from pathlib import Path
from fractions import Fraction as F
from qec_model import CHOICES,bits,syn,expected,correct_distribution,standard,graph,certify,verify_certificate,fstr
P=Path(__file__).parent
YS=list(itertools.product((0,1),repeat=2))
def norm(x):return [F(z,sum(x))for z in x]
def joint(ep,fp):
    j={}
    for e in range(8):
        s=syn(e)
        for y in YS:j[e,y]=ep[e]*fp[2*(s[0]^y[0])+(s[1]^y[1])]
    assert sum(j.values())==1;return j
def tables(j,r):
    cells={}
    for y in YS:
        for c in CHOICES:
            a=b=F(0)
            for e in range(8):
                for actual,x in correct_distribution(c,r):
                    z=e^actual;w=j[e,y]*x;a+=w*(z==0);b+=w*(sum(bits(z))>=2)
            cells[y,c]=(a,b)
    return cells
def robust(js,r):
    ts=[tables(j,r)for j in js];bas=[expected(j,standard,r)for j in js];best=None
    for cs in itertools.product(CHOICES,repeat=4):
        rr=[sum(t[y,c][0]for y,c in zip(YS,cs))for t in ts]
        ll=[sum(t[y,c][1]for y,c in zip(YS,cs))for t in ts]
        if any(a<b[0]or z>b[1]for a,z,b in zip(rr,ll,bas)):continue
        key=(min(rr),sum(rr),-max(ll),tuple(-c for c in cs))
        if best is None or key>best[0]:best=(key,dict(zip(YS,cs)))
    assert best is not None
    return best[1]
def graph_correlated(ep,fp,policy,r):
    s=graph([F(0)]*3,[F(0)]*2,policy,r)
    ev=[]
    for b in itertools.product((0,1),repeat=3):
        ev.append(fstr(ep[sum(a<<i for i,a in enumerate(b))]))
    rv=[]
    for a,b,c,y,z in itertools.product((0,1),repeat=5):
        e=a+2*b+4*c;k=syn(e);rv.append(fstr(fp[2*(k[0]^y)+(k[1]^z)]))
    s['factors']=[{'scope':['e0','e1','e2'],'values':ev},{'scope':['e0','e1','e2','y0','y1'],'values':rv}]+s['factors'][5:]
    return s
def main():
    rng=random.Random(3012312);rows=[];wins=0;base_tot=opt_tot=F(0)
    for i in range(32):
        profiles=[]
        for k in range(3):
            ew=[rng.randrange(80,161)]+[rng.randrange(1,16)for _ in range(7)]
            # assign a dominant correlated two-bit error in some vertices
            ew[3+(i+k)%5]+=rng.randrange(0,20)
            fw=[rng.randrange(55,101)]+[rng.randrange(1,16)for _ in range(3)]
            profiles.append((norm(ew),norm(fw)))
        r=F(rng.randrange(0,16),100);js=[joint(*x)for x in profiles];alt=robust(js,r);bas=[expected(j,standard,r)for j in js];cand=[expected(j,alt,r)for j in js]
        assert all(x[0]>=y[0]and x[1]<=y[1]for x,y in zip(cand,bas))
        aa=min(z[0]for z in bas);bb=min(z[0]for z in cand);wins+=bb>aa;base_tot+=aa;opt_tot+=bb
        certs=[]
        for (ep,fp),want in zip(profiles,cand):
            s=graph_correlated(ep,fp,alt,r);c=certify(s);assert verify_certificate(s,c)
            vals=list(map(F,c['output']['values']));assert vals[2]+vals[3]==want[0]and vals[1]+vals[3]==want[1];certs.append(c['spec_sha256'])
        for mix in [(F(1,3),)*3,(F(1,2),F(1,3),F(1,6)),(F(1,8),F(1,8),F(3,4))]:
            j={k:sum(w*x[k]for w,x in zip(mix,js))for k in js[0]};a,b=expected(j,standard,r),expected(j,alt,r);assert b[0]>=a[0]and b[1]<=a[1]
        rows.append({'noise_profiles':[{'data_error_pattern_probs':list(map(fstr,ep)),'report_flip_pattern_probs':list(map(fstr,fp))}for ep,fp in profiles],'correction_failure':fstr(r),'baseline_vertices':[[fstr(y)for y in x]for x in bas],'candidate_vertices':[[fstr(y)for y in x]for x in cand],'policy':{str(k):a for k,a in alt.items()},'exact_trace_hashes':certs,'strict_worst_case_restoration_gain':bb>aa})
    out={'scope':'synthetic X-only 3-bit repetition code; uncertain joint data/readout errors modeled by convex hull of three laws and fixed failed-recovery probability per family; all 256 allowed policies enumerated; no general QEC/hardware claim','families':len(rows),'vertex_checks':len(rows)*3,'fresh_mixture_checks':len(rows)*3,'strict_worst_case_gains':wins,'baseline_mean_worst_case_restoration':fstr(base_tot/32),'candidate_mean_worst_case_restoration':fstr(opt_tot/32),'no_vertex_restoration_or_logical_regressions':True,'rows':rows}
    (P/'qec-robust-receipt.json').write_text(json.dumps(out,indent=2)+'\n');print({k:v for k,v in out.items()if k!='rows'})
if __name__=='__main__':main()
