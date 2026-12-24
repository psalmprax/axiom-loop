"""Small fixed ridge cost model for certified finite-field execution routes.

Training only sees calibration rows; prediction only accepts dimensions,
certified order and index. No held-out measured timing enters selection.
"""
import math
from statistics import median
import numpy as np

ARMS=("dense","cached","polynomial","bostan","compact")


def _features(d,k,n):
    if (type(d) is not int or type(k) is not int or type(n) is not int
            or not 1<=d<=128 or not 0<=k<=d or not 0<=n<2**63):
        raise ValueError("invalid route features")
    a,b,c=math.log2(d)/7,math.log2(k+1)/8,math.log2(n.bit_length()+1)/6
    return [1.,a,b,c,a*c,b*c,float(n<k)]


def _features_for(row):
    return _features(row["dimension"],row["order"],row["index"])


def _cost(row):
    if set(row["ns"])!=set(ARMS):
        raise ValueError("missing route")
    for samples in row["ns"].values():
        if (type(samples) is not list or len(samples)!=3 or
            any(type(t) is not int or not 0<t<=10**12 for t in samples)):
            raise ValueError("invalid timing samples")
    return {arm:median(row["ns"][arm]) for arm in ARMS}


def heuristic(d,k,n):
    """A transparent cost proxy, not fitted to validation results."""
    _features(d,k,n)
    # Once cached powers exist, approximate matrix-vector work; Bostan-
    # Mori uses three short polynomial convolutions per bit.
    if n<k or k==0:
        return "bostan"
    return "compact" if k<d else "cached"


def fit(rows):
    if len(rows)<12 or len({r["family"] for r in rows})<2:
        raise ValueError("insufficient calibration diversity")
    if len({(r["case"],r["index"]) for r in rows})!=len(rows):
        raise ValueError("duplicate calibration sample")
    X=np.array([_features_for(r) for r in rows])
    costs=[_cost(r) for r in rows]
    reg=.05*np.eye(X.shape[1])
    reg[0,0]=1e-8
    return {arm:[round(float(v),9) for v in np.linalg.solve(X.T@X+reg,X.T@np.log(
        [c[arm]/c["bostan"] for c in costs]))] for arm in ARMS}


def route(model,d,k,n):
    if (set(model)!=set(ARMS) or any(type(w) is not list or len(w)!=7 or
           any(type(x) not in (int,float) or not math.isfinite(x) for x in w)
           for w in model.values())):
        raise ValueError("invalid policy model")
    x=np.array(_features(d,k,n))
    return min(ARMS,key=lambda arm:float(x@np.array(model[arm])))


def compare(calibration,holdout):
    if not holdout or {r["case"] for r in calibration}&{r["case"] for r in holdout}:
        raise ValueError("holdout cases must be disjoint")
    if len({(r["case"],r["index"]) for r in holdout})!=len(holdout):
        raise ValueError("duplicate held-out sample")
    model=fit(calibration)
    rows=[]
    for r in holdout:
        d,k,n=r["dimension"],r["order"],r["index"]
        choice=route(model,d,k,n)
        fixed=heuristic(d,k,n)
        times=_cost(r)
        rows.append(dict(case=r["case"],index=n,chosen=choice,heuristic=fixed,
                         learned_ns=times[choice],heuristic_ns=times[fixed],fixed_ns=times))
    learned=sum(r["learned_ns"] for r in rows)
    by_case={}
    for c in sorted({r["case"] for r in rows}):
        rr=[r for r in rows if r["case"]==c]
        total=sum(r["learned_ns"] for r in rr)
        competitors={arm:sum(r["fixed_ns"][arm] for r in rr) for arm in ARMS}
        competitors["heuristic"]=sum(r["heuristic_ns"] for r in rr)
        by_case[c]={arm:t/total for arm,t in competitors.items()}
    ratios={arm:sum(r["fixed_ns"][arm] for r in rows)/learned for arm in ARMS}
    ratios["heuristic"]=sum(r["heuristic_ns"] for r in rows)/learned
    return dict(model=model,holdout=rows,ratios=ratios,by_case=by_case,
                promoted=all(min(s.values())>=1.03 for s in by_case.values()))
