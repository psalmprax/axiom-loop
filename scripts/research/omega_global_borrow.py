"""Conservative whole-interval assignment to exact clean registered gaps.
A borrowed slot must be unobserved by the original circuit over the entire interval,
and the independent source checker must certify both zero endpoints. END intervals
may be live at exit and are never borrowed. No circuit is emitted by this planner.
"""
from bisect import bisect_left, insort
from heapq import heappush, heappop
from collections import defaultdict, Counter

def plan(scratch, gaps):
    ordered=sorted(scratch,key=lambda x:(x[1],x[2],x[0]))
    idle=sorted(gaps,key=lambda x:(x[1],x[2],x[0])); by_start=0;free=[];pending=[];borrowed=[];remaining=[]
    for q,a,b,kind in ordered:
        while by_start<len(idle) and idle[by_start][1]<=a:
            w,g,h=idle[by_start];insort(free,(h,w,g));by_start+=1
        while pending and pending[0][0]<=a:
            _,h,w,g=heappop(pending)
            if h>a:insort(free,(h,w,g))
        cutoff=bisect_left(free,(a+1,-1,-1));del free[:cutoff]
        idx=bisect_left(free,(b,-1,-1))
        if kind!='END' and idx<len(free):
            h,w,g=free.pop(idx);borrowed.append((q,a,b,kind,w,g,h));heappush(pending,(b,h,w,g))
        else:remaining.append((q,a,b,kind))
    return borrowed,remaining

def verify(scratch,gaps,borrowed,remaining):
    expected=Counter(scratch);actual=Counter(remaining);used=defaultdict(list);valid=set(gaps)
    for q,a,b,kind,w,g,h in borrowed:
        if kind not in ('ZERO','HMR') or (w,g,h) not in valid or not g<=a<b<=h:raise ValueError('borrow guard')
        actual[q,a,b,kind]+=1;used[w].append((a,b))
    if expected!=actual:raise ValueError('interval partition')
    for w,rows in used.items():
        rows.sort()
        if any(a<prev_b for (_,prev_b),(a,_) in zip(rows,rows[1:])):raise ValueError('slot overlap')
    return len(borrowed)

def coverage(scratch,gaps,borrowed):
    events=defaultdict(lambda:[0,0,0]);counts=Counter()
    for rows,k in ((scratch,0),(gaps,1),(borrowed,2)):
        for _,a,b,*_ in rows:events[a][k]+=1;events[b][k]-=1
    live=idle=used=0;prev=0
    for t,(dl,di,du) in sorted(events.items()):
        if t>prev:counts[live,idle,used]+=t-prev
        live+=dl;idle+=di;used+=du;prev=t
    if live or idle or used:raise ValueError('unbalanced endpoints')
    p=max(l for l,i,u in counts);a=max(l-u for l,i,u in counts)
    return {'original_peak':p,'planned_peak':a,'max_simultaneous_borrowed':max(u for l,i,u in counts),'peak_steps_before':sum(n for (l,i,u),n in counts.items() if l==p),'steps_at_original_peak_after':sum(n for (l,i,u),n in counts.items() if l-u==p),'over_49_before':sum(n for (l,i,u),n in counts.items() if l>49),'over_49_after':sum(n for (l,i,u),n in counts.items() if l-u>49),'optimistic_over_49':sum(n for (l,i,u),n in counts.items() if l-i>49),'optimistic_at_60':sum(n for (l,i,u),n in counts.items() if l-i>=60),'borrowed_operation_slots':sum(n*u for (l,i,u),n in counts.items())}

if __name__=='__main__':
 import json,sys
 scratch=[(int(q),int(a),int(b),kind) for q,a,b,kind in map(str.split,open(sys.argv[1]))]
 gaps=[tuple(map(int,l.split())) for l in open(sys.argv[2])]
 borrowed,remaining=plan(scratch,gaps);result=coverage(scratch,gaps,borrowed)
 result['certified_placement_intervals']=verify(scratch,gaps,borrowed,remaining);result['scratch_intervals']=len(scratch);result['registered_gaps']=len(gaps);result['registered_wires_used']=len({r[4] for r in borrowed});result['status']='SCREEN_ONLY_NO_NEW_CIRCUIT'
 print(json.dumps(result,indent=2));open(sys.argv[3],'w').write(json.dumps({'summary':result,'assignments':borrowed},separators=(',',':'))+'\n')
