import sys,pathlib,itertools,hashlib,json,statistics,collections
from fractions import Fraction
ROOT=pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from metagenesis import ExactAccess,ShotAccess
from metagenesis_version_space import family,experiment_masks,conditional_discovery
F=family(); M=experiment_masks(); FULL=(1<<len(F))-1
result={"source":hashlib.sha256((ROOT/"metagenesis_version_space.py").read_bytes()).hexdigest(),"family_size":len(F),"r10_masks":len(M)}
def run(oracle,shot=False):
    a=ShotAccess(oracle,64) if shot else ExactAccess(oracle,64)
    r=conditional_discovery(a,3)
    return r,a
r0,a0=run(lambda w:0)
witness=next(w for n in range(1,9) for w in itertools.product((0,1),repeat=n) if w not in a0.cache)
r1,a1=run(lambda w:int(w==witness))
rs,aas=run(lambda w:int(w==witness),True)
result["hidden_singleton"]={"word":witness,"minimal_state_count":len(witness)+2,"r10_status":r1["status"],"r10_horizon":r1["tested_horizon"],"r10_reads":r1["reads"],"identical_exact_transcript":list(a0.cache.items())==list(a1.cache.items()),"r10_wrong_at_witness":r1["model"].predict(witness)!=1,"noiseless_iid_statistical_status":rs["status"],"shots_wrong_at_witness":rs["model"].predict(witness)!=1,"shots":aas.preparations}
profiles={"unit":lambda w:1,"length":lambda w:1+len(w),"asymmetric":lambda w:1+sum(1 if i==0 else 8 for i in w)}
# Build masks using independent evaluation rather than R10 dedup logic.
raw=[]
for n in range(9):
    for w in itertools.product((0,1),repeat=n):
        raw.append((w,sum(1<<i for i,m in enumerate(F) if m.predict(w))))
assert set(mask for _,mask in raw)==set(mask for _,mask in M)
def build(p,policy,choices):
    arr=[(w,k,p(w)) for w,k in choices];out={}
    def rec(pool,queries,cost):
        if pool.bit_count()==1:
            i=pool.bit_length()-1;out[i]=(queries,cost);return
        options=[]
        for w,mask,c in arr:
            n1=(pool&mask).bit_count();n0=pool.bit_count()-n1
            if min(n1,n0)==0:continue
            if policy=="r10":key=(max(n1,n0),len(w),w)
            elif policy=="shortest":key=(len(w),w)
            elif policy=="weighted":key=(-Fraction(min(n1,n0),c),max(n1,n0),c,len(w),w)
            options.append((key,w,mask,c))
        _,w,mask,c=min(options)
        rec(pool&mask,queries+1,cost+c);rec(pool&~mask,queries+1,cost+c)
    rec(FULL,0,0); assert len(out)==len(F);return out
for pname,p in profiles.items():
    cheapest={}
    for w,mask in raw:
        if mask not in cheapest or (p(w),len(w),w)<(p(cheapest[mask]),len(cheapest[mask]),cheapest[mask]):cheapest[mask]=w
    cm=[(w,mask) for mask,w in cheapest.items()]
    lost=[(w,cheapest[mask]) for w,mask in M if p(w)>p(cheapest[mask])]
    scores={"shortest":build(p,"shortest",M),"r10":build(p,"r10",M),"weighted":build(p,"weighted",M),"weighted_complete":build(p,"weighted",cm)}
    stats={}
    for policy,out in scores.items():
        queries=[q for q,c in out.values()];costs=[c for q,c in out.values()]
        diff=[out[i][1]-scores["r10"][i][1] for i in out]
        stats[policy]={"mean_queries":statistics.mean(queries),"max_queries":max(queries),"mean_cost":statistics.mean(costs),"max_cost":max(costs),"cost_wins_ties_losses":[sum(d<0 for d in diff),sum(d==0 for d in diff),sum(d>0 for d in diff)]}
    result[pname]={"mask_cost_alternatives_lost":len(lost),"largest_lost_cost":max((p(w)-p(v) for w,v in lost),default=0),"statistics":stats}
print(json.dumps(result,indent=2))
