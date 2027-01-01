"""Deterministic order-only optimizer pass selection.

Features are bounded structural proxies, never semantic certificates. Every
eligible pass is returned exactly once, preserving pass identity and manifest.
The checkpoint engine retains full proof and strict Pareto admission.
"""
from __future__ import annotations
from fractions import Fraction
from hashlib import sha256
import json
from collections import defaultdict
MAX_SCAN=8192
WINDOW=256
SCORE_VERSION="qos.pass-selector.v1"
CLASSICAL={"X","CX","CCX","SWAP"}
COST={"rank_geometry_v3":3,"rank_geometry_refeed":2,"disjoint_inverse":1,"parallel_components":6}

def canonical(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode()
def digest(x):return sha256(canonical(x)).hexdigest()

def _windows(gates):
    n=len(gates)
    if n<=MAX_SCAN:return [(0,n)]if n else []
    count=MAX_SCAN//WINDOW
    starts=[i*(n-WINDOW)//(count-1)for i in range(count)]
    return [(s,s+WINDOW)for s in starts]

def features(circuit):
    """Scan <=8192 literal gate rows in fixed disjoint evenly-spaced windows.
    No transformation or proof call, no full-circuit traversal for large IR.
    """
    g=circuit["gates"];n=len(g)
    f={"gate_count":n,"sampled_rows":0,"windows":0,"opaque":0,"ccx":0,"inverse_removed":0,"inverse_tlike_removed":0,
       "rank_proxy_tlike":0,"shared_runs":0,"max_shared_run":0,"commuting_extra_pairs":0,"commuting_extra_tlike_pairs":0}
    for lo,hi in _windows(g):
        f["windows"]+=1;f["sampled_rows"]+=hi-lo
        # Exact cancellation opportunity in sampled classical segments,
        # no candidate object allocated. O(window) memory.
        last={};active=[];previous=[];recent=[]
        for row in g[lo:hi]:
            op,*w=row
            if op not in CLASSICAL:
                f["opaque"]+=1;last.clear();active.clear();previous.clear();recent.clear();continue
            f["ccx"]+=int(op=="CCX")
            key=(op,*sorted(w)) if op=="SWAP" else (op,*sorted(w[:2]),w[2]) if op=="CCX" else tuple(row)
            # Extra overlap-commuting inverse signal for parallel pass.
            # Bounded lookback, not a pass implementation or guarantee.
            overlap=False
            for old,oldkey in reversed(recent[-8:]):
                if oldkey==key:
                    if overlap:
                        f["commuting_extra_pairs"]+=1;f["commuting_extra_tlike_pairs"]+=int(op=="CCX")
                    break
                ow=old[1:]
                comm=(not set(w)&set(ow)) if(op=="SWAP"or old[0]=="SWAP")else(w[-1]not in ow[:-1]and ow[-1]not in w[:-1])
                if not comm:break
                overlap|=bool(set(w)&set(ow))
            recent.append((row,key))
            if len(recent)>8:recent.pop(0)
            i=last.get(w[0]) if w else None
            if i is not None and active[i]==key and all(last.get(q)==i for q in w):
                active[i]=None;f["inverse_removed"]+=2;f["inverse_tlike_removed"]+=2*int(op=="CCX")
                for q,v in previous[i].items():
                    if v is None:last.pop(q,None)
                    else:last[q]=v
            else:
                i=len(active);active.append(key);previous.append({q:last.get(q)for q in w})
                for q in w:last[q]=i
        # Shared-control contiguous rank proxy. Disjoint input/output roles,
        # conservative upper rank bound min(rows,cols); not a claimed win
        # because affine frame overhead may make the actual candidate worse.
        i=lo
        while i<hi:
            if g[i][0]!="CCX":i+=1;continue
            _,a,b,y=g[i];states={a:({b},{y}),b:({a},{y})};end=i+1
            while end<hi and g[end][0]=="CCX":
                _,a,b,y=g[end];next_states={}
                for c,(I,O)in states.items():
                    if c not in (a,b):continue
                    x=b if c==a else a
                    if y==c or x in O or y in I:continue
                    next_states[c]=(I,O)
                if not next_states:break
                for c,(I,O)in next_states.items():I.add(b if c==a else a);O.add(y)
                states=next_states;end+=1
            ctl=min(states);I,O=states[ctl]
            parity=set()
            for _,a,b,y in g[i:end]:
                x=b if a==ctl else a;k=(x,y)
                if k in parity:parity.remove(k)
                else:parity.add(k)
            if end-i>1:
                f["shared_runs"]+=1;f["max_shared_run"]=max(f["max_shared_run"],end-i)
                ii={x for x,y in parity};oo={y for x,y in parity}
                f["rank_proxy_tlike"]+=max(0,(end-i)-min(len(ii),len(oo)))
            i=end
    return f

def bucket(f):
    r=f["rank_proxy_tlike"]>0;i=f["inverse_removed"]>0
    return "mixed" if r and i else "rank" if r else "inverse" if i else "plateau"

def _benefit(record):
    a=record.get("input_metric");b=record.get("output_metric")
    if type(a)is not dict or type(b)is not dict:return 0
    if record.get("decision")!="accepted":return 0
    t=a["toffoli_like"]-b["toffoli_like"];g=a["gates"]-b["gates"]
    if min(t,g)<0:return 0
    return (16*t+g)*1_000_000//max(1,a["gates"])

def _accum(s,record):
    s["trials"]+=1;s["accepted"]+=int(record.get("decision")=="accepted");s["benefit_ppm_sum"]+=_benefit(record)

def train(observations,*,sources,fresh_fixture_sha256):
    """Frozen non-holdout training only. Exact integer sufficient statistics."""
    stats={};global_stats={}
    for f,r in observations:
        p=r.get("pass",{});name=p.get("name");fp=p.get("fingerprint")
        if type(name)is not str or type(fp)is not str or name=="adopt_verified_R2":continue
        if r.get("decision")not in ("accepted","rejected"):raise ValueError("unrecognized historical decision")
        k=fp+":"+bucket(f)
        _accum(stats.setdefault(k,{"trials":0,"accepted":0,"benefit_ppm_sum":0}),r)
        _accum(global_stats.setdefault(fp,{"trials":0,"accepted":0,"benefit_ppm_sum":0}),r)
    return {"version":SCORE_VERSION,"feature_scan_cap":MAX_SCAN,"window":WINDOW,"cost_classes":COST,"sources":sources,"fresh_fixture_sha256":fresh_fixture_sha256,
            "stats":stats,"global_stats":global_stats,"history_pass_trials":sum(x["trials"]for x in global_stats.values()),
            "scope":"advisory structural opportunity and frozen empirical prior; no proof, no permanent pass suppression"}
def empty_model():return train([],sources=[],fresh_fixture_sha256="untrained")

def _prior(model,fp,b,history):
    z=model["stats"].get(fp+":"+b,model["global_stats"].get(fp,{}))
    trials=z.get("trials",0);accept=z.get("accepted",0);gain=z.get("benefit_ppm_sum",0)
    # Only current job's already committed past, never another heldout job.
    for r in history:
        p=r.get("pass")
        rfp=p.get("fingerprint") if type(p)is dict else r.get("fingerprint")
        if rfp==fp and r.get("decision")in ("accepted","rejected"):
            trials+=1;accept+=int(r["decision"]=="accepted");gain+=_benefit(r)
    return trials,accept,gain

def score(f,name,fp,model,history):
    denom=max(1,f["sampled_rows"])
    if name=="disjoint_inverse":
        signal=(16*f["inverse_tlike_removed"]+f["inverse_removed"])*1_000_000//denom
    elif name in ("rank_geometry_v3","rank_geometry_refeed"):
        signal=(16*f["rank_proxy_tlike"]+f["shared_runs"])*1_000_000//denom
        if name=="rank_geometry_refeed":signal//=2 # shallow subset proxy; no guarantee
    elif name=="parallel_components":
        signal=(32*f["commuting_extra_tlike_pairs"]+2*f["commuting_extra_pairs"]+
                (16*f["rank_proxy_tlike"]+f["shared_runs"]+16*f["inverse_tlike_removed"]+f["inverse_removed"])//2)*1_000_000//denom
    else:
        signal=0
    trials,success,gain=_prior(model,fp,bucket(f),history)
    # Laplace smoothing prevents a zero-probability or permanently suppressed
    # pass. Unknown/untried passes retain an explicit exploration floor.
    chance=Fraction(success+1,trials+2)
    historical=Fraction(gain,max(1,trials)*4)
    exploration=Fraction(1,1+trials)
    cost=COST.get(name,2)
    if name=="parallel_components"and f["gate_count"]>=4096:cost=3
    s=(signal*chance+historical+exploration)/cost
    return s,{"signal_ppm":signal,"cost_class":cost,"prior_trials":trials,"prior_accepted":success,"prior_benefit_ppm_sum":gain,
              "score_num":s.numerator,"score_den":s.denominator}

class Selector:
    """Root core hook: selector(best, eligible[(Pass,manifest)], history)."""
    def __init__(self,model=None):
        self.model=json.loads(canonical(model))if model is not None else empty_model()
        if self.model.get("version")!=SCORE_VERSION or self.model.get("feature_scan_cap")!=MAX_SCAN or self.model.get("window")!=WINDOW or self.model.get("cost_classes")!=COST:
            raise ValueError("selector model ABI")
        self.model_sha256=digest(self.model)
        self._key=None;self._features=None
        self.work={"calls":0,"feature_scans":0,"sampled_rows":0}
        self.last=None
    def __call__(self,best,eligible,history):
        rows=list(eligible)
        # Advisory feature cache bound to actual incumbent object and known
        # engine output identity. Restart re-scans but cannot change ranking.
        # Hold only one current feature vector; no circuit object retained.
        # The controller already binds the initial source hash. Without an
        # event, simply rescan bounded windows; don't serialize a huge IR
        # just to construct an advisory cache key.
        key=(history[-1].get("output_sha256")or history[-1].get("output"))if history else None
        if key is None or self._key!=key:
            self._key=key;self._features=features(best);self.work["feature_scans"]+=1;self.work["sampled_rows"]+=self._features["sampled_rows"]
        f=self._features;ranked=[];ids=set()
        for i,row in enumerate(rows):
            if not isinstance(row,(tuple,list))or len(row)!=2:raise ValueError("eligible pass ABI")
            p,m=row
            if type(m)is not dict or type(m.get("name"))is not str or type(m.get("fingerprint"))is not str or m["fingerprint"]in ids:raise ValueError("invalid or duplicate eligible fingerprint")
            fp=m["fingerprint"];ids.add(fp);s,z=score(f,m["name"],fp,self.model,history)
            ranked.append((s,i,row,z))
        ranked.sort(key=lambda t:(-t[0],t[1])) # ties preserve canonical input order
        self.work["calls"]+=1
        self.last={"incumbent_sha256":key,"features":f,"scores":[{"name":r[2][1]["name"],"fingerprint":r[2][1]["fingerprint"],**r[3]}for r in ranked]}
        return [r[2]for r in ranked]
