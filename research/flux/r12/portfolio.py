"""One shared transcript for structural and categorical hypotheses.
No validation leakage: predictions frozen before sampling untouched words.
"""
from structural import *
from competitive import universe, masks, verify as verify_catalog

def discover(access,rng,train_budget=150,audit_budget=55):
    if type(train_budget) is not int or type(audit_budget) is not int or train_budget<2 or audit_budget<1 or train_budget+audit_budget>access.limit:raise ValueError("budget")
    initial_budget=min(125,train_budget*5//6)
    structural_model,P,S,reason=build(access,initial_budget)
    viable=all(structural_model.predict(w)==y for w,y in access.cache.items())
    pop=universe()
    idx={w:i for i,w in enumerate(domain())}
    lookup=dict(masks())
    pool=(1<<len(pop))-1
    for w,y in access.cache.items():pool&=lookup[w] if y else ~lookup[w]
    sig=tuple(structural_model.predict(w) for w in domain())
    # If two representations agree on whole domain, no finite-scope distinction.
    if viable and any(sig==pop[i][2] and (pool>>i)&1 for i in range(len(pop))):viable=False
    while access.reads<train_budget:
        if pool.bit_count()+int(viable)<=1:break
        best=None
        for w,mask in masks():
            if w in access.cache:continue
            ones=(pool&mask).bit_count()+(sig[idx[w]] if viable else 0)
            zeros=pool.bit_count()+int(viable)-ones
            if min(ones,zeros)==0:continue
            k=(max(ones,zeros),len(w),w,mask)
            if best is None or k<best:best=k
        if best is None:break
        _,_,w,mask=best
        y=access(w)
        if type(y) is not int or y not in A:raise ValueError("exact binary")
        pool&=mask if y else ~mask
        viable=viable and sig[idx[w]]==y
    training=tuple(access.cache.items())
    if not pool and not viable:return dict(status="REFUSE_TRAIN",model=None,upper=None,reads=access.reads,route=None)
    # Prefer catalogue when both survive: no superiority assertion for an
    # ambiguous structural candidate; select canonical minimal description.
    if pool:
        i=min((i for i in range(len(pop)) if (pool>>i)&1),key=lambda j:(len(pop[j][0].outputs),j))
        model=pop[i][0];route="catalog"
    else:model=structural_model;route="structural"
    unknown=[w for w in domain() if w not in access.cache]
    audit=tuple((w,access(w)) for w in rng.sample(unknown,min(audit_budget,len(unknown))))
    if any(type(y) is not int or y not in A for _,y in audit):raise ValueError("exact binary")
    mismatch=sum(model.predict(w)!=y for w,y in audit)
    upper=None if mismatch else max_misses(len(unknown),len(audit))
    result=dict(status="REFUSE_AUDIT" if mismatch else "FINITE_RISK_BOUND",model=None if mismatch else model,
                reads=access.reads,upper=upper,route=route,rank=len(model.matrices[0]) if route=="structural" else None,
                training=training,audit=audit,P=P,S=S)
    if route=="catalog":
        result.update(candidate=i,train=list(training),audit=list(audit),remaining=pool.bit_count(),unknown_before_audit=len(unknown),mismatches=mismatch,domain_size=len(domain()),confidence_numerator=19,confidence_denominator=20)
    return result

def portfolio_admitted(r):
    if r.get("route")=="catalog":
        return verify_catalog(r) and Fraction(r["upper"],len(domain()))<=Fraction(1,20)
    if r.get("route")=="structural":return risk_admitted(r)
    return False
