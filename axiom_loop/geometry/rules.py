"""Empirical rule selector. Training and evaluation sets must be separate.
A learned policy is ranked by verified gate count, refusals and search work;
no learned rule is a proof and all outputs require independent checking.
"""
from dataclasses import dataclass
from .charts import discover,verify,anf_baseline

@dataclass(frozen=True)
class Policy:
    rule:str
    training_count:int
    verified_cost:int
    refusals:int
    search_products:int

def learn(problems,rules=("balanced","target","low_degree","orbit"),**budget):
    if not problems:raise ValueError("empty training panel")
    policies=[]
    for rule in rules:
        g=ref=work=0
        for n,t in problems:
            base=anf_baseline(n,t);cert,m=discover(n,t,rule=rule,**budget)
            work+=m['products']
            if cert is None:g+=base.and_count;ref+=1
            else:
                if not verify(cert,t):raise AssertionError("unverified training answer")
                g+=min(cert.and_count,base.and_count)
        policies.append(Policy(rule,len(problems),g,ref,work))
    return sorted(policies,key=lambda p:(p.verified_cost,p.refusals,p.search_products,p.rule))

def apply_policy(n,target,policy,**budget):
    c,m=discover(n,target,rule=policy.rule,**budget)
    base=anf_baseline(n,target)
    if c is None or c.and_count>=base.and_count:return base,m
    if not verify(c,target):raise AssertionError("unverified held-out")
    return c,m
