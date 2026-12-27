"""Conservative exact cancellation in receipt-contained KMB candidate windows.

Only unconditional CX/CCX/X and Z/CZ/CCZ operations participate. Unknown,
measurement, swap, or guard operations are barriers. Identical self-inverse
operations may cancel across intervening commuting operations. We preserve
original candidate event indices to avoid claiming full decoder provenance.
"""
import hashlib,json


def digest(x): return hashlib.sha256(json.dumps(x,separators=(',',':')).encode()).hexdigest()


def materialize(proposal):
    out=[]; coords=[]
    for i,step in enumerate(proposal['steps']):
        for g in step['pre']+step['body']:
            out.append(g);coords.append(i)
    for g in proposal['tail']:
        out.append(g);coords.append(len(proposal['steps']))
    return out,coords


def typed(g):
    o,qs,b,c=g
    return o in (17,33,49,16,32,48) and b is None and c is None and len(qs)=={17:1,33:2,49:3,16:1,32:2,48:3}[o] and len(set(qs))==len(qs)


def commute(a,b):
    if not typed(a) or not typed(b): return False
    oa,qa,*_=a;ob,qb,*_=b
    at=qa[-1] if oa&1 else None;bt=qb[-1] if ob&1 else None
    ac=set(qa[:-1] if at is not None else qa);bc=set(qb[:-1] if bt is not None else qb)
    return at not in bc and bt not in ac


def cancel(events, *, lookback=256):
    """Returns surviving original indices and exact commuting cancellation pairs."""
    live=[];pairs=[];depth=0
    for i,g in enumerate(events):
        if g[0]==129: depth+=1
        elif g[0]==1:
            depth-=1
            if depth<0: raise ValueError('bad guard scope')
        if depth==0 and typed(g):
            for k in range(len(live)-1,max(-1,len(live)-lookback-1),-1):
                j=live[k];old=events[j]
                if old==g:
                    pairs.append((j,i)); live.pop(k); break
                if not commute(g,old): break
            else:
                live.append(i);continue
            if pairs and pairs[-1][1]==i: continue
        live.append(i)
    if depth: raise ValueError('unbalanced guard')
    return live,pairs


def verify_cancellations(events,pairs,expected_survivors):
    """Independent backwards proof of each cancellation in original order.

    Replay the submitted proof using a direct conservative read/write-set
    criterion. Every removed operation is an involution and the intervening
    surviving operations commute. Guard depth is checked independently.
    """
    guarded=set();depth=0
    for i,g in enumerate(events):
        if g[0]==129: depth+=1
        if depth: guarded.add(i)
        if g[0]==1: depth-=1
        if depth<0: raise ValueError('guard underflow')
    if depth: raise ValueError('guard mismatch')
    removed=set()
    for a,b in pairs:
        if not (0<=a<b<len(events)) or a in removed or b in removed or a in guarded or b in guarded or events[a]!=events[b] or not typed(events[a]):
            raise ValueError('bad pair')
        if any(j not in removed and (j in guarded or not commute(events[a],events[j])) for j in range(a+1,b)):
            raise ValueError('noncommuting cancellation')
        removed.update((a,b))
    if expected_survivors!=[i for i in range(len(events)) if i not in removed]: raise ValueError('survivor mismatch')
    return {'status':'EXACT_LOCAL_COMMUTING_INVOLUTIONS','pairs':len(pairs),'removed':len(removed)}


def overlap_profile(ranges,lo,hi):
    """Pointwise simultaneous proved-clean ranges, clipping to source peak."""
    from collections import Counter,defaultdict
    if lo>hi:raise ValueError('reversed profile range')
    ev=defaultdict(int);byq=defaultdict(list)
    for q,a,b in ranges:
        if a>b:raise ValueError('bad interval')
        byq[q].append((a,b));a=max(a,lo);b=min(b,hi)
        if a<b:ev[a]+=1;ev[b]-=1
    for vals in byq.values():
        if any(b>c for (a,b),(c,d) in zip(sorted(vals),sorted(vals)[1:])):raise ValueError('overlap per wire')
    hist=Counter();runs=[];last=lo;n=0;segments=[]
    for i,delta in sorted(ev.items()):
        if i>last:
            hist[n]+=i-last
            if n>0:
                if runs and runs[-1][1]==last:runs[-1][1]=i
                else:runs.append([last,i])
                segments.append([last,i,n])
        n+=delta;last=i
    if n:raise ValueError('unbalanced overlap')
    hist[0]+=hi-last
    return {'distinct_peak_coordinates_relieved':sum(b-a for a,b in runs),'wire_event_coordinates_relieved':sum(k*v for k,v in hist.items()),'longest_contiguous_relief':max((b-a for a,b in runs),default=0),'max_simultaneous_virtual':max(hist,default=0),'pointwise_min_local_scratch':49-max(hist,default=0),'histogram':dict(sorted(hist.items())),'union':runs,'segments':segments}
