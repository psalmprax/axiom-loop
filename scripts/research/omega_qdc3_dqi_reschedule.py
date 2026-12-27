"""DAG reschedule an exact DQI window. No complete binary emitted by screen."""
import argparse,heapq,json,random
from pathlib import Path
from omega_qdc_dirty_lifetime import window
from omega_r9_prune_clean import sha
from apedp_dyn.omega_qdc_measurement import verify_schedule,mandatory_live

def schedule(events,opens,closes,policy,seed=0):
    # Partition at classical guard boundaries; preserve every q/b trace within.
    rng=random.Random(seed);out=[];start=0
    def block(a,b):
        if a==b:return []
        last={};succ=[[] for _ in range(b-a)];ind=[0]*(b-a)
        for i in range(a,b):
            o,qs,bit,cond=events[i];keys=[('q',q) for q in qs]+[('b',v) for v in set((bit,cond)) if v is not None];deps=set(last[k] for k in keys if k in last)
            for j in deps:succ[j-a].append(i)
            ind[i-a]=len(deps)
            for k in keys:last[k]=i
        # Reverse DAG critical-path length; tie-break using source order or path.
        critical=[1]*(b-a)
        for i in range(b-1,a-1,-1):critical[i-a]=1+max((critical[j-a] for j in succ[i-a]),default=0)
        heap=[]
        def push(i):
            d=len(opens.get(i,()))-len(closes.get(i,()))
            key= (d,-int(bool(closes.get(i))),i) if policy=='memory' else (d,-critical[i-a],i) if policy=='critical' else (d,rng.random(),i)
            heapq.heappush(heap,(key,i))
        for i in range(a,b):
            if not ind[i-a]:push(i)
        result=[]
        while heap:
            _,i=heapq.heappop(heap);result.append(i)
            for j in succ[i-a]:
                ind[j-a]-=1
                if not ind[j-a]:push(j)
        if len(result)!=b-a:raise ValueError('DAG cycle')
        return result
    for i,(op,*_) in enumerate(events):
        if op in (1,129):out+=block(start,i);out.append(i);start=i+1
    out+=block(start,len(events));return out

def profile(order,opens,closes,initial):
    active=set(initial);peak=len(active);at=0;over49=0;hist={}
    for pos,i in enumerate(order):
        for k in opens.get(i,()):
            if k in active:raise ValueError('duplicate lifetime')
            active.add(k)
        v=len(active);hist[v]=hist.get(v,0)+1
        if v>peak:peak=v;at=pos
        if v>49:over49+=1
        for k in closes.get(i,()):
            if k not in active:raise ValueError('lifetime order')
            active.remove(k)
    return {'peak':peak,'peak_index':at,'over_49_steps':over49,'histogram':hist,'ending_live':len(active)}

def evaluate(path,life,witness):
    rows=[(int(q),int(l),int(h),t) for q,l,h,t in map(str.split,life.read_text().splitlines())]
    peak=[r for r in rows if r[1]<=witness<r[2]];lo=min(r[1] for r in peak);hi=max(r[2] for r in peak)
    if hi-lo>300000:return {'witness':witness,'window':[lo,hi],'status':'WINDOW_BUDGET_EXCEEDED'}
    events,_=window(path,lo,hi);opens={};closes={};initial=[]
    for q,a,b,t in rows:
        if a>=hi or b<=lo:continue
        k=(q,a,b)
        if a<lo:initial.append(k)
        else:opens.setdefault(a-lo,[]).append(k)
        if b<=hi:closes.setdefault(b-1-lo,[]).append(k)
    source=profile(range(len(events)),opens,closes,initial);result=[]
    for policy,seed in [('memory',0),('critical',0)]+[('random',i) for i in range(12)]:
        order=schedule(events,opens,closes,policy,seed);proof=verify_schedule(events,order);p=profile(order,opens,closes,initial)
        result.append({'policy':policy,'seed':seed,'profile':p,'certificate':proof,'order':order})
    b=min(result,key=lambda r:(r['profile']['peak'],r['profile']['over_49_steps'],r['policy'],r['seed']))
    print('window',witness,lo,hi,'peak',source['peak'],'->',b['profile']['peak'],'over49',source['over_49_steps'],'->',b['profile']['over_49_steps'],flush=True)
    bound=mandatory_live(events,[(q,a-lo,b-1-lo) for q,a,b,_ in peak],witness-lo)
    return {'witness':witness,'window':[lo,hi],'mandatory_live':bound,'source':source,'selected':b,'candidates':[{k:v for k,v in r.items() if k!='order'} for r in result]}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('lifetimes',type=Path);p.add_argument('out',type=Path);p.add_argument('witness',nargs='+',type=int);a=p.parse_args();rows=[evaluate(a.source,a.lifetimes,w) for w in a.witness];a.out.write_text(json.dumps({'source_sha256':sha(a.source),'lifetimes_sha256':sha(a.lifetimes),'windows':rows,'complete_circuit_emitted':False},separators=(',',':'))+'\n')
