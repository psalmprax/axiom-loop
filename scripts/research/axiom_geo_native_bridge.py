"""Find shorter exact affine-frame bridges across actual native CCX seams.
No HMR is crossed; all physical wires at both boundaries are preserved.
Minimal-new-direction search inside the sum of endpoint spans.
"""
import argparse,json,random
from pathlib import Path
from itertools import combinations
from functools import lru_cache
from axiom_loop.geometry.charts import Basis,combine,truth
from axiom_loop.geometry.live_quotient import align_controls,coord
ONE=(1<<64)-1

def trace(lines):
    v=truth(6)[1:]+[0]*6;groups=[];seg=[]
    for i,line in enumerate(lines):
        p=line.split();op=p[0]
        if op=='CCX':seg.append((i,v[:]))
        def q(i):return int(p[i][1:])
        if op=='CX':v[q(2)]^=v[q(1)]
        elif op=='X':v[q(1)]^=ONE
        elif op=='SWAP':v[q(1)],v[q(2)]=v[q(2)],v[q(1)]
        elif op=='CCX':v[q(3)]^=v[q(1)]&v[q(2)]
        elif op=='HMR':
            if seg:groups.append(seg+[(i,v[:])]);seg=[]
            v[q(1)]=0
        elif op in ('CZ','Z','NEG','BIT_STORE0','BIT_STORE1','BIT_INVERT','REGISTER','APPEND_TO_REGISTER'):pass
        else:raise ValueError(op)
    return groups

def intersection(a,b):
    # Kernel of the quotient map A->V/B, tracking complete A coordinates.
    B=Basis(b);R=Basis();out=[]
    for i,x in enumerate(a):
        r,m=R.reduce(B.reduce(x)[0],1<<i)
        if r:R.add(r,m)
        else:out.append(combine(a,m))
    return list(Basis(out).key())

def extension(a,i):
    b=Basis(i);out=[]
    for x in a:
        if b.add(x):out.append(x)
    return out

def subspaces(n):
    v={0:{()}}
    for d in range(1,n+1):
        vv=set()
        for u in v[d-1]:
            B=Basis(u)
            for x in range(1,1<<n):
                if B.reduce(x)[0]:vv.add(Basis((*u,x)).key())
        v[d]=vv
    return v

def contains(a,b):
    B=Basis(a);return all(not B.reduce(x)[0]for x in b)

def canonical(v):
    # Full affine row reduction, constant separated, zero rows retained.
    v=list(v);ops=[];n=len(v)
    for i in range(n):
        if v[i]&1:v[i]^=ONE;ops.append(f'X q{i}')
    pos=0
    for bit in reversed(range(1,64)):
        p=next((j for j in range(pos,n)if v[j]>>bit&1),None)
        if p is None:continue
        if p!=pos:v[pos],v[p]=v[p],v[pos];ops.append(f'SWAP q{pos} q{p}')
        for j in range(n):
            if j!=pos and v[j]>>bit&1:v[j]^=v[pos];ops.append(f'CX q{pos} q{j}')
        pos+=1
    return v,ops

def basis_move(a,b):
    ca,oa=canonical(a);cb,ob=canonical(b)
    if ca!=cb:raise ValueError('not same affine span')
    return oa+list(reversed(ob))

def exact_product(K,target,limit):
    # Test all affine left parities if within cap; constants do not matter
    # modulo K, so enumerate nonconstant directions only.
    ks=[ONE]+extension(K,[ONE]);B=Basis(ks);goal=B.reduce(target)[0]
    if not goal:return None,0
    vals=[0]*(1<<(len(ks)-1))
    for m in range(1,len(vals)):
        j=(m&-m).bit_length()-1;vals[m]=vals[m^(1<<j)]^ks[j+1]
    masks=sorted(range(1,len(vals)),key=lambda m:(m.bit_count(),m))
    probes=0
    for m in masks[:limit]:
        x=vals[m];R=Basis();probes+=1
        for j in range(1,len(ks)):R.add(B.reduce(x&ks[j])[0],1<<j)
        r,n=R.reduce(goal)
        if not r:
            y=combine(ks,n);z=x&y;lin=coord(ks,target^z)
            return (ks,m<<1,n,lin),probes
    return None,probes

def bridge(a,b,limit=2048):
    A=list(Basis([ONE]+a).key());B=list(Basis([ONE]+b).key());I=intersection(A,B)
    ea=extension(A,I);eb=extension(B,I);na,nb=len(ea),len(eb)
    if na>nb or nb>4:return None,dict(reason='shape',a=na,b=nb,probes=0)
    SA=subspaces(na);SB=subspaces(nb);fulla=tuple(1<<j for j in range(na));fullb=tuple(1<<j for j in range(nb))
    def frame(ra,rb):return I+[combine(ea,m)for m in ra]+[combine(eb,m)for m in rb]
    counts=dict(probes=0,transitions=0)
    @lru_cache(None)
    def dfs(ra,rb):
        if len(rb)==nb:return [] if not ra else None
        a0=frame(ra,rb)
        for rb2 in sorted(SB[len(rb)+1]):
            if not contains(rb2,rb):continue
            for ra2 in [ra]+(sorted(SA[len(ra)-1]) if ra else []):
                if not contains(ra,ra2):continue
                if len(ra2)>nb-len(rb2):continue
                K=frame(ra2,rb);a1=frame(ra2,rb2)
                if len(a1)>13:continue
                new=extension(a1,K)[0]
                old=extension(a0,K)
                if len(old)>1:continue
                target=new^(old[0]if old else 0)
                w,n=exact_product(K,target,limit);counts['probes']+=n;counts['transitions']+=1
                if w is None:continue
                rest=dfs(ra2,rb2)
                if rest is not None:return [(a0,a1,old[0]if old else 0,w)]+rest
        return None
    r=dfs(fulla,())
    counts.update(a=na,b=nb,states=dfs.cache_info().currsize,found=r is not None)
    if r is None:return None,counts
    # Construct literal native path, carrying all twelve physical wires.
    cur=a[:];ops=[]
    for a0,a1,old,w in r:
        K,m,n,l=w;pre=K[1:]+[old];pre+=[0]*(12-len(pre));t=len(K)-1
        ops+=basis_move(cur,pre)
        ss=[None]+list(range(len(K)-1));p,q,al=align_controls(m,n,ss)
        ops+=al+[f'CCX q{p} q{q} q{t}']+list(reversed(al))
        for i in range(1,len(K)):
            if l>>i&1:ops.append(f'CX q{i-1} q{t}')
        if l&1:ops.append(f'X q{t}')
        pre[t]^=(combine(K,m)&combine(K,n))^combine(K,l)
        cur=pre
    ops+=basis_move(cur,b)
    return ops,counts

def run(source,out):
    lines=source.read_text().splitlines();groups=trace(lines);rows=[];best=None
    for gi,seq in enumerate(groups):
        # Prefer shorter windows; try every 3-5 CCX interval with strict
        # lower-bound reduction possible, within a bounded left search.
        for span in range(3,6):
            for i in range(len(seq)-span):
                j=i+span;l,a=seq[i];r,b=seq[j]
                A=len(Basis([ONE]+a));B=len(Basis([ONE]+b));u=len(Basis([ONE]+a+b))
                if u-A>=span or u-A>4:continue
                ops,info=bridge(a,b,limit=512);row=dict(segment=gi,start=i,end=j,old=span,**info)
                if ops:
                    k=sum(z.startswith('CCX ')for z in ops);row['new']=k
                    if k<span and (best is None or span-k>best[0]):
                        best=(span-k,l,r,ops);print('FOUND',row,flush=True)
                rows.append(row);out.write_text(json.dumps(dict(rows=rows),indent=2)+'\n')
    if best:
        delta,l,r,ops=best;t='\n'.join(lines[:l]+ops+lines[r:])+'\n'
        out.with_suffix('.kmx').write_text(t)
    out.write_text(json.dumps(dict(rows=rows,improvement=best[0]if best else 0),indent=2)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('out',type=Path);a=p.parse_args();run(a.source,a.out)
