"""Held-out calibration of finite candidate vote fractions, not universal confidence."""
from collections import defaultdict
from hashlib import sha256

def calibrate(rows):
    # Split by actual tensor identity, keep faults on the same captured block
    # together; the study passes structural tensor hashes when available.
    def fold(r):return int(sha256(str(r.get("tensor_key",r["id"])).encode()).hexdigest()[:8],16)%3
    train=[r for r in rows if fold(r)!=2];test=[r for r in rows if fold(r)==2]
    if not train or not test:raise ValueError("calibration split")
    def outcome(r):return int(r["8"]["recovered_original"])
    def bin_(r):return min(2,r["8"]["votes"]//3)
    counts=defaultdict(lambda:[0,0])
    for r in train:
        z=counts[bin_(r)];z[0]+=outcome(r);z[1]+=1
    global_rate=(1+sum(map(outcome,train)))/(2+len(train))
    def score(f):return sum((f(r)-outcome(r))**2 for r in test)/len(test)
    def calibrated(r):
        yes,n=counts[bin_(r)];return (yes+1)/(n+2) if n else global_rate
    return {"train":len(train),"holdout":len(test),"raw_vote_brier":score(lambda r:r["8"]["votes"]/8),"constant_brier":score(lambda r:global_rate),
            "calibrated_brier":score(calibrated),"bins":dict(counts),"scope":"fault-injection replay; confidence not admission"}

def subgroup_audit(rows):
    """Report fault-recovery rates by observed tensor degree; no human fairness inference."""
    by=defaultdict(list)
    for r in rows:
        if r["faults"]==1:by[r["degree"]].append(int(r["8"]["recovered_original"]))
    return {str(k):{"recovered":sum(v),"total":len(v),"fraction":sum(v)/len(v)} for k,v in sorted(by.items())}
