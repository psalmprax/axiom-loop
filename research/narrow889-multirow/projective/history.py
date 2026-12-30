"""Exact abstract static-history coverage and reversible scheduling components.
Not a full native decoder nor proof all abstract histories are legal syndromes.
"""
from collections import Counter
import json,random,math,hashlib
from pathlib import Path
P=Path(__file__).parent
N=34
# Independent reflected and degree-bound dynamic programs.
def reflected():
    live=Counter({(0,0,0):1});stopped=Counter();levels=[]
    for k in range(1,N+1):
        nxt=Counter()
        for (m,par,f),n in live.items():
            for b in (0,1):
                mm,pp,ff=(m+1,par,f+1) if b else(max(0,m-1),par^(m==0),f)
                if mm>N-k:stopped[k,mm,pp,ff]+=n
                else:nxt[mm,pp,ff]+=n
        live=nxt;levels.append(dict(k=k,live=sum(live.values()),stopped=sum(n for (i,*_),n in stopped.items()if i==k)))
    return live,stopped,levels
def direct_dp():
    live=Counter({(34,35,0):1});stopped=Counter()
    for k in range(1,N+1):
        nxt=Counter()
        for (a,b,f),n in live.items():
            for t in (0,1):
                targetA=(a>b)^bool(t);aa=a-2*targetA;bb=b-2*(not targetA);ff=f+t
                if aa<0 or bb<0:stopped[k,aa,bb,ff]+=n
                else:nxt[aa,bb,ff]+=n
        live=nxt
    return live,stopped
def dstate(a,b,f):
    d=a-b;return ((abs(d)-1)//2,int(d>0),f)
def history(b):
    a,bnd=34,35;targets=[];m=0;par=0;cnt=0
    for k,fb in enumerate(b):
        if a<0 or bnd<0:break
        assert a-bnd==2*k-4*cnt-1
        assert (a>bnd)==(2*cnt<k)
        assert abs(a-bnd)==1+2*m and bool(a>bnd)==bool(par)
        assert (m==0)==(cnt==k//2)
        assert a==34-2*cnt and bnd==35-2*(k-cnt)
        target=(a>bnd)^bool(fb);targets.append(int(target));cnt+=target
        if fb:m+=1
        elif m:m-=1
        else:par^=1
        if target:a-=2
        else:bnd-=2
        assert (a<0 or bnd<0)==(cnt>=18 or k+1-cnt>=18)==(m>N-(k+1))
    # Inverse decode target bit from prefix popcount, padding only after stop.
    old=[];c=0
    for k,t in enumerate(targets):
        assert c<18 and k-c<18
        old.append(int(bool(t)^(2*c<k)));c+=t
    assert old==list(b[:len(old)])
    return targets,a,bnd
# Literal X/CX/CCX dirty ladder. All are positive permutations, complete basis equality ensures coherent phase-free equivalence.
def mcx(cs,t,dirty):
    n=len(cs)
    if n==0:return [(t,)]
    if n==1:return [(cs[0],t)]
    if n==2:return [(cs[0],cs[1],t)]
    d=dirty[:n-2];assert len(d)==n-2 and len(set([*cs,t,*d]))==n+1+len(d)
    chain=[(cs[0],cs[1],d[0])]+[(cs[i+1],d[i-1],d[i])for i in range(1,n-2)]
    last=(cs[-1],d[-1],t)
    return chain+[last]+chain[::-1]+chain[1:]+[last]+chain[1:][::-1]
def increment(bits,dirty,control=None):
    out=[]
    for i in reversed(range(len(bits))):
        cs=([control]if control is not None else[])+bits[:i]
        out+=mcx(cs,bits[i],dirty)
    return out
def invert(g):return g[::-1]
def run(g,x):
    for op in g:
        *cs,t=op
        if all((x>>c)&1 for c in cs):x^=1<<t
    return x
def valbits(x,bits):return sum(((x>>i)&1)<<j for j,i in enumerate(bits))
def setbits(x,bits,v):
    for j,i in enumerate(bits):
        if bool(x>>i&1)!=bool(v>>j&1):x^=1<<i
    return x
def neg_mcx(cs,pattern,t,dirty):
    xs=[(c,)for c,p in zip(cs,pattern)if not p]
    return xs+mcx(cs,t,dirty)+xs[::-1]
def less_than(bits,T,t,dirty):
    if T<=0:return []
    if T>=1<<len(bits):return [(t,)]
    out=[];n=len(bits)
    for i in range(n-1,-1,-1):
        if T>>i&1:
            cs=bits[i:];p=[0]+[(T>>k)&1 for k in range(i+1,n)]
            out+=neg_mcx(cs,p,t,dirty)
    return out
def eq(bits,T,t,dirty):return neg_mcx(bits,[(T>>k)&1 for k in range(len(bits))],t,dirty)
def predicates(k,bits,outs,dirty):
    # outputs initially0 or arbitrary toggle semantics. Active prefix condition only for reachable a<=k.
    pref,gap,active=outs
    return less_than(bits,(k+1)//2,pref,dirty)+eq(bits,k//2,gap,dirty)+less_than(bits,18,active,dirty)+less_than(bits,k-17,active,dirty)
def ccx(g):return sum(len(x)==3 for x in g)
def main():
    live,stop,levels=reflected();dl,ds=direct_dp()
    assert live==Counter({dstate(a,b,f):n for(a,b,f),n in dl.items()})
    assert stop==Counter({(k,*dstate(a,b,f)):n for(k,a,b,f),n in ds.items()})
    total=2**34;complete=sum(live.values());canonical_stop=sum(stop.values())
    assert complete==math.comb(34,17)
    assert sum(n*2**(34-k)for(k,m,p,f),n in stop.items())+complete==total
    assert max(f for k,m,p,f in stop)==18 and max(f for m,p,f in live)==17
    rng=random.Random(301230);checked=0
    for n in range(17):
        for i in range(1<<n):history([(i>>j)&1 for j in range(n)]);checked+=1
    for _ in range(20000):history([rng.randrange(2)for _ in range(34)]);checked+=1
    archive=P/'evidence/adversarial/static-fallback-receipt.json';r=json.loads(archive.read_text());zero=Counter();normal_zero=0;fall=0
    for row in r['rows']:
        b=[f for h,f in row['packed']];t,a,d=history(b);active=row['packed'][:len(t)]
        assert len(t)==row['counts'].get('A',0)+row['counts'].get('B',0)
        assert sum(t)==row['counts'].get('A',0) and len(t)-sum(t)==row['counts'].get('B',0)
        assert all(not f or not h for h,f in active)
        zero[sum(not h for h,f in active)]+=1;normal_zero+=sum(not h and not f for h,f in active);fall+=sum(f for h,f in active)
    # Bounce encode y=(not b, m XOR allones if not b). y→y+1 mod128,
    # then decode. Restores arbitrary4 dirty bits.
    bits=list(range(6));b=6;dirty=list(range(7,11))
    enc=[(b,)]+[(b,i)for i in bits]
    bounce=enc+increment(bits+[b],dirty)+invert(enc)
    bcheck=0
    for x in range(1<<11):
        m=x&63;bit=(x>>6)&1
        em,eb=(m+1,1)if bit and m<63 else (m,0)if bit else (m-1,0)if m else(0,1)
        y=run(bounce,x)
        assert y==(x&~127)|(eb<<6)|em and run(invert(bounce),y)==x;bcheck+=1
    # Controlled popcount increment on six-bit count over one history bit.
    inc=increment(bits,dirty,6);icheck=0
    for x in range(1<<11):
        y=run(inc,x);assert y==(x&~63)|(((x&63)+((x>>6)&1))&63) and run(invert(inc),y)==x;icheck+=1
    # Selector predicates with output toggle semantics; independent arbitrary dirty controls and outputs.
    dirty=list(range(9,13));outs=[6,7,8];pchecks=0;cost=[]
    for k in range(35):
        g=predicates(k,bits,outs,dirty);cost.append(dict(k=k,predicate_CCX=ccx(g),compute_copy_uncompute_CCX=2*k*ccx(inc)+ccx(g)))
        for a in range(k+1):
            flags=(int(2*a<k)|int(a==k//2)<<1|int(a<18 and k-a<18)<<2)
            for x in range(1<<7):
                z=a|(x<<6);assert run(g,z)==z^(flags<<6);pchecks+=1
    summary=dict(abstract_raw_histories=total,abstract_complete=complete,raw_early_stop_completions=total-complete,canonical_stopped_prefixes=canonical_stop,canonical_histories=complete+canonical_stop,standalone_history_min_bits=(complete+canonical_stop-1).bit_length(),max_active_fallbacks=18,max_complete_fallbacks=17,levels=levels,stop_counts={k:sum(n for(i,*_),n in stop.items()if i==k)for k in range(18,35)},explicit_history_checks=checked,archived_rows=len(r['rows']),archived_active_zero_head_distribution=zero,archived_active_fallbacks=fall,archived_active_normal_zero=normal_zero,archived_max_active_zero=max(zero),literal_bounce_basis_checks=bcheck,literal_increment_basis_checks=icheck,literal_predicate_basis_checks=pchecks,bounce_CCX=ccx(bounce),controlled_increment_CCX=ccx(inc),predicate_cost_by_prefix=cost,total_forward_schedule_predicate_CCX=sum(x['compute_copy_uncompute_CCX']for x in cost[:34]),scope='abstract histories and isolated positive permutation components; no whole native decoder width/score claim')
    (P/'history.json').write_text(json.dumps(summary,indent=2)+'\n');print({k:v for k,v in summary.items()if k not in ('levels','predicate_cost_by_prefix','stop_counts')})
if __name__=='__main__':main()
