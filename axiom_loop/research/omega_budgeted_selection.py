"""Held-out equal-budget offline evaluation of compiler arm selection.

All arm costs are independently evaluated first. Training chooses arm sets;
the holdout is never consulted while choosing a policy. This is replay, not
an online training claim.
"""
from collections import defaultdict
from itertools import combinations
from hashlib import sha256

def evaluate(rows,budget=2):
    if not rows or any("group" not in r or "id" not in r or not r.get("costs") for r in rows):raise ValueError("rows")
    arms=sorted(rows[0]["costs"])
    if not 1<=budget<=len(arms) or any(set(r["costs"])!=set(arms) for r in rows):raise ValueError("arms")
    # Group duplicate tensor contents in the same split; no repeated-tensor leakage.
    def fold(r):return int(sha256(str(r.get("tensor_key",r["id"])).encode()).hexdigest()[:8],16)%4
    train=[r for r in rows if fold(r)!=3];test=[r for r in rows if fold(r)==3]
    if not train or not test:raise ValueError("split")
    choices=list(combinations(arms,budget))
    def choose(rs):
        return min(choices,key=lambda p:(sum(min(r["costs"][x] for x in p) for r in rs),p))
    fixed=choose(train);groups=defaultdict(list)
    for r in train:groups[r["group"]].append(r)
    adaptive={a:choose(rs) for a,rs in groups.items()}
    f=a=oracle=0;wins=loss=ties=0
    for r in test:
        x=min(r["costs"][i] for i in fixed);y=min(r["costs"][i] for i in adaptive.get(r["group"],fixed))
        f+=x;a+=y;oracle+=min(r["costs"].values())
        wins+=y<x;loss+=y>x;ties+=y==x
    return {"train":len(train),"holdout":len(test),"split":"deterministic tensor-content groups","arms_per_test":budget,"fixed_arms":fixed,"adaptive_by_group":adaptive,
            "fixed_total":f,"adaptive_total":a,"all_arm_oracle_total":oracle,"adaptive_wins":wins,"adaptive_losses":loss,"ties":ties}
