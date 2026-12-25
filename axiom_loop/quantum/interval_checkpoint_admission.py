"""Conservative interval-level checkpoint selection and cost frontier.

Coverage is measured against source peak ranges, never a proof of globally
linked physical width. Only independently certified zero-extra-Toffoli
segments are admitted by default. Overlapping intervals cannot be added
as independent replacements. Costed nonlinear options remain research only.
"""
from __future__ import annotations

def merge(intervals):
    out=[]
    for a,b in sorted((int(a),int(b)) for a,b in intervals):
        if a>=b:raise ValueError('invalid half-open interval')
        if out and a<=out[-1][1]:out[-1]=(out[-1][0],max(out[-1][1],b))
        else:out.append((a,b))
    return out

def intersect_length(A,B):
    A=merge(A);B=merge(B);i=j=total=0
    while i<len(A) and j<len(B):
        a,b=A[i];c,d=B[j];total+=max(0,min(b,d)-max(a,c))
        if b<=d:i+=1
        else:j+=1
    return total

def admit_verified_intervals(prior,records,binary_ids,peak_ranges,width_limit=891):
    selected=[dict(x) for x in prior]
    for r in records:
        if not (r.get('verified') is True and r.get('source_binary_exact') is True and
                r.get('phase_classical_restoration_exact') is True and r['index'] in binary_ids and
                r['source_toffoli']==r['candidate_toffoli'] and 0<r['width']<=width_limit):
            continue
        selected.append(dict(index=r['index'],kind='adaptive_fixed_rank',start=r['start'],end=r['end'],
                             width=r['width'],additional_toffoli=0))
    selected.sort(key=lambda x:x['start'])
    if any(x['end']>y['start'] for x,y in zip(selected,selected[1:])):
        raise ValueError('overlapping candidate replacements')
    intervals=[(x['start'],x['end']) for x in selected]
    total=sum(b-a for a,b in merge(peak_ranges));covered=intersect_length(intervals,peak_ranges)
    return dict(status='CERTIFIED_LOCAL_INTERVALS_ONLY',accepted_windows=len(selected),
                covered_peak_steps=covered,source_peak_steps=total,remaining_peak_steps=total-covered,
                peak_coverage_fraction=covered/total if total else 0,
                minimum_local_width=min((x['width'] for x in selected),default=None),
                maximum_admitted_local_width=max((x['width'] for x in selected),default=None),
                competition_promotion=False,full_circuit_verified=False,windows=selected)

def budget_frontier(options,base_intervals,peak_ranges,budget):
    """0/1 exact knapsack on disjoint candidates. Returns a research plan."""
    if budget<0:raise ValueError('negative budget')
    eligible=[]
    for r in options:
        seg=[(r['start'],r['end'])]
        if intersect_length(seg,base_intervals):continue
        cost=int(r['additional_toffoli'])
        if cost<0:raise ValueError('negative overhead')
        gain=intersect_length(seg,peak_ranges)
        if gain and cost<=budget:eligible.append((r,cost,gain))
    eligible.sort(key=lambda x:x[0]['start'])
    if any(x[0]['end']>y[0]['start'] for x,y in zip(eligible,eligible[1:])):
        raise ValueError('overlapping nonlinear options')
    dp={0:(0,())}
    for r,c,g in eligible:
        for t,(val,ids) in list(dp.items()):
            nt=t+c
            if nt<=budget and (nt not in dp or dp[nt][0]<val+g):dp[nt]=(val+g,ids+(r['index'],))
    t,(g,ids)=max(dp.items(),key=lambda x:(x[1][0],-x[0]))
    return dict(status='HYPOTHETICAL_BUDGET_ONLY',budget=budget,additional_toffoli=t,
                added_peak_steps=g,selected_indices=list(ids),selected_windows=len(ids),
                candidate_count=len(eligible),competition_promotion=False)
