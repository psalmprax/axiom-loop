"""Fail-closed accounting of *all* source lifetimes above a physical width cap.

Coverage is a source-step diagnostic, never a certification of a globally
allocated quantum circuit. Separate staged macro receipts from local proofs.
"""
from __future__ import annotations
from collections import Counter

def _union(intervals):
    out=[]
    for a,b in sorted(intervals):
        if not (0<=a<b):raise ValueError('invalid interval')
        if out and a<=out[-1][1]:out[-1]=(out[-1][0],max(out[-1][1],b))
        else:out.append((a,b))
    return out

def overwidth_ledger(source_ranges,verified_local,prior_intervals,target):
    if target<=0:raise ValueError('invalid width target')
    src=sorted((int(a),int(b),int(w)) for a,b,w in source_ranges if w>target)
    if any(a<0 or a>=b for a,b,w in src) or any(b>c for (a,b,w),(c,d,z) in zip(src,src[1:])):
        raise ValueError('overlapping or invalid source ranges')
    admitted=[]
    for r in verified_local:
        if (r.get('verified') is True and r.get('source_binary_exact') is True
                and r.get('phase_classical_restoration_exact') is True
                and 0<r.get('width',0)<=target
                and r.get('candidate_toffoli',float('inf'))<=r.get('source_toffoli',-1)):
            admitted.append((r['start'],r['end']))
    previous=_union(prior_intervals);total=_union(previous+admitted)
    def coverage(intervals):
        h=Counter();i=0
        for a,b,w in src:
            while i<len(intervals) and intervals[i][1]<=a:i+=1
            j=i
            while j<len(intervals) and intervals[j][0]<b:
                x,y=intervals[j];h[w]+=max(0,min(b,y)-max(a,x));j+=1
        return h
    hist=Counter()
    for a,b,w in src:hist[w]+=b-a
    before=coverage(previous);after=coverage(total)
    remaining={w:hist[w]-after[w] for w in sorted(hist)}
    return {'status':'PROJECTED_INTERVAL_UNION_ONLY','target':target,
            'source_overwidth_steps':sum(hist.values()),
            'prior_projected_covered':sum(before.values()),
            'new_projected_covered':sum(after.values())-sum(before.values()),
            'residual_overwidth_steps':sum(remaining.values()),
            'source_histogram':dict(sorted(hist.items())),
            'remaining_histogram':remaining,'admitted_local_intervals':len(admitted),
            'full_circuit_verified':False,'competition_promotion':False}
