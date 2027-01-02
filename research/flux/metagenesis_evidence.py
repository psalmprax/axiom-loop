"""Portable finite-horizon receipt and verifier.

Independent of the learning routine. Checks supplied observation records,
not truth of measurements. Statistical receipts store terminal binomial counts,
not individual shots; the recorded confidence remains conditional on IID.
"""
from itertools import product
from math import log,sqrt,isfinite
from metagenesis import ShotAccess

def export_observations(access,certificate):
    m=certificate.model
    receipt={"status":certificate.status,"horizon":certificate.horizon,"limit":access.limit,
             "model":None if m is None else {"alphabet":list(m.alphabet),"outputs":list(m.outputs),
              "transitions":[list(t) for t in m.transitions],"start":m.start},
             "observations":[{"word":list(w),"value":y} for w,y in sorted(access.cache.items())],
             "reads":access.reads,"preparations":access.preparations,"symbol_steps":access.symbol_steps}
    if isinstance(access,ShotAccess):
        receipt["shot"]={"alpha":access.alpha,"checkpoints":list(access.checkpoints),
          "terminal_counts":[{"word":list(w),"n":n,"ones":ones,"radius":r} for w,(n,ones,r) in sorted(access.trials.items())]}
    return receipt
def verify_observations(r):
    """Fail closed on malformed/incomplete evidence or mismatched predictions."""
    try:
        H=r["horizon"];limit=r["limit"];m=r["model"];status=r["status"]
        if type(H) is not int or H < -1 or type(limit) is not int or limit<1:return False
        if status not in ("ABSTAIN","EXACT_HORIZON","STATISTICAL_HORIZON"):return False
        obs={}
        for entry in r["observations"]:
            w=tuple(entry["word"])
            if w in obs:return False
            obs[w]=entry["value"]
        if len(obs)!=r["reads"] or len(obs)>limit:return False
        if "shot" in r:
            if status=="EXACT_HORIZON":return False
            a=r["shot"]["alpha"];check=r["shot"]["checkpoints"]
            if not (0<a<1) or not check or any(type(n) is not int or n<1 for n in check) or sorted(set(check))!=check:return False
            seen=set();shots=steps=0
            for t in r["shot"]["terminal_counts"]:
                w=tuple(t["word"]);n=t["n"];ones=t["ones"]
                if w in seen or type(n) is not int or n not in check or type(ones) is not int or not 0<=ones<=n:return False
                seen.add(w);shots+=n;steps+=n*len(w)
                rad=sqrt(log(2*limit*len(check)/a)/(2*n))
                if not isfinite(t["radius"]) or abs(t["radius"]-rad)>1e-12:return False
                if w in obs:
                    if obs[w] not in (0,1) or not (ones/n-rad>.5 or ones/n+rad<.5) or obs[w]!=int(ones/n>.5):return False
                elif n!=check[-1] or ones/n-rad>.5 or ones/n+rad<.5:return False
            if not set(obs)<=seen or len(seen)>limit or shots!=r["preparations"] or steps!=r["symbol_steps"]:return False
        else:
            if status=="STATISTICAL_HORIZON" or r["preparations"]!=len(obs) or r["symbol_steps"]!=sum(map(len,obs)):return False
        if H<0:return status=="ABSTAIN"
        if m is None:return False
        alpha=m["alphabet"];outs=m["outputs"];tr=m["transitions"];start=m["start"]
        if not alpha or len(set(alpha))!=len(alpha) or not outs or len(tr)!=len(outs) or type(start) is not int or not 0<=start<len(outs):return False
        if any(len(row)!=len(alpha) or any(type(j) is not int or not 0<=j<len(outs) for j in row) for row in tr):return False
        # Reject huge claimed horizons without enumerating beyond evidence size.
        if H>=len(obs):return False
        required=0;level=1
        for _ in range(H+1):
            required+=level
            if required>len(obs):return False
            level*=len(alpha)
        for n in range(H+1):
            for w in product(alpha,repeat=n):
                if w not in obs:return False
                q=start
                for a in w:q=tr[q][alpha.index(a)]
                if outs[q]!=obs[w]:return False
        return True
    except (ValueError,TypeError,KeyError,IndexError,OverflowError,ZeroDivisionError):
        return False
