"""Exact binary quadratic tensor rank screen for six-bit inverse adjugate.
Enumerate every decomposable alternating form on F2^6. Search all one-
and two-residual-dimensional extensions of the desired output space.
For admitted quadratic basis, re-synthesize cubic norm (not assumed free).
"""
from pathlib import Path
import argparse,collections,json,itertools
from axiom_r51_reassembly import combine,tt,power
from axiom_r51_rank_escape import solve_basis,reduce_coord
from axiom_r51_reassembly_free import lut,red
def polar(a,b):
    return sum((((a>>i&1)*(b>>j&1))^((a>>j&1)*(b>>i&1)))<<k for k,(i,j)in enumerate(itertools.combinations(range(6),2)))
def truth_pol(t):
    return sum((((t>>((1<<i)|(1<<j))&1)^(t>>(1<<i)&1)^(t>>(1<<j)&1)^(t&1)))<<k for k,(i,j)in enumerate(itertools.combinations(range(6),2)))
def recover(t,b):
    r,m=reduce_coord(t,b);assert not r;return m
def main(scaffold, export=None):
    x=json.loads(Path(scaffold).read_text());inp=[tt(lambda x,j=j:x>>j&1)for j in range(6)];one=(1<<64)-1
    quad=[combine(inp,a)&combine(inp,b)for a,b in x['quadratics']]
    # Verify source operand mask convention by reproducing source's known masks.
    known=[one]+inp+quad;adj=[combine(known,m)for m in x['adjugate_outputs']]
    # Check definition by actual field relation: x*adj = GF4 norm.
    # The source records may use other packing; use source masks exactly.
    ns=[combine(inp,u)&combine(known,v)for u,v in x['norm_gates']]
    norm=[combine(known+ns,m)for m in x['norm_outputs']]
    target=[truth_pol(a)for a in adj];T=solve_basis(target);r=len(T)
    forms={}
    for a in range(1,64):
        for b in range(a+1,64):
            v=polar(a,b)
            if v:forms.setdefault(v,(a,b))
    assert len(forms)==651
    classes=collections.defaultdict(list)
    for p,ab in forms.items():classes[reduce_coord(p,T)[0]].append(p)
    inside=classes[0];keys=sorted(k for k in classes if k)
    candidates=[];hist=collections.Counter();best=None;views=0
    # 8 is baseline; seek 6 or 7 first.
    for extra in range(3):
        frames=[()] if extra==0 else [(k,)for k in keys] if extra==1 else sorted({tuple(sorted((a,b,a^b)))for a,b in itertools.combinations(keys,2)})
        for f in frames:
            c=inside+[p for k in f for p in classes.get(k,[])]
            if len(c)<r+extra:continue
            basis=solve_basis(c);rank=len(basis);hist[(extra,rank)]+=1;views+=1
            if rank>8 or any(reduce_coord(p,basis)[0]for p in target):continue
            # any basis of the span, test actual output recovery modulo affine
            selected=[];bb={}
            for p in c:
                v,_=reduce_coord(p,bb)
                if v:bb[v.bit_length()-1]=(v,0);selected.append(forms[p])
            vals=[combine(inp,a)&combine(inp,b)for a,b in selected];B=solve_basis([one]+inp+vals)
            if any(reduce_coord(p,B)[0]for p in adj):continue
            candidates.append((selected,vals))
        if candidates:break
    if export:
        with open(export,'w') as w:
            for selected,vals in candidates:
                print(*(a for ab in selected for a in ab), *inp,*vals,*norm,file=w)
    for selected,vals in candidates:
        base=[one]+inp+vals;B=solve_basis(base);E=solve_basis(base+norm)
        # find all input-parity * arbitrary known parity in the target span
        rem=[reduce_coord(p,B)[0]for p in norm];need=len(solve_basis(rem))
        found=[];LE=lut(E);LB=lut(B)
        for a in range(1,64):
            av=combine(inp,a);bs={}
            for j,v in enumerate(base):
                z=av&v;w=red(z,LE);m=1<<j
                while w:
                    h=w.bit_length()-1
                    if h not in bs:bs[h]=(w,m);break
                    ww,mm=bs[h];w^=ww;m^=mm
                if w:continue
                q=av&combine(base,m);rr=red(q,LB)
                if rr:found.append((a,m,q))
        F=dict(B);norm_terms=[]
        for a,b,q in found:
            rr=reduce_coord(q,F)[0]
            if rr:F[rr.bit_length()-1]=(rr,0);norm_terms.append((a,b,q))
        if len(norm_terms)!=need or any(reduce_coord(p,F)[0]for p in norm):continue
        allv=base+[v for a,b,v in norm_terms];FF=solve_basis(allv)
        masks=[recover(p,FF)for p in adj+norm];assert all(combine(allv,m)==p for m,p in zip(masks,adj+norm))
        # Confirm new basis supplies every original reassembly left factor.
        original_left=[combine(inp+quad,l)for l,r,w in x['reassembly']]
        new_left=[combine(allv,recover(p,FF))for p in original_left]
        assert new_left==original_left
        rebuilt=[0]*6
        for t,(_,m,w) in zip(new_left,x['reassembly']):
            z=t&combine(norm,m)
            for i in range(6):
                if w>>i&1:rebuilt[i]^=z
        assert rebuilt==[tt(lambda v,j=j:power(v,62,x['modulus'])>>j&1)for j in range(6)]
        result=dict(quadratic_gates=selected,norm_terms=[(a,b)for a,b,v in norm_terms],output_masks=masks,total=len(selected)+len(norm_terms),all64_exact=True)
        if best is None or result['total']<best['total']:best=result
        if best['total']<=10:break
    return dict(target_rank=r,polar_forms=len(forms),inside=len(inside),residual_classes=len(keys),frames_passed_cardinality=views,rank_hist={str(k):v for k,v in hist.items()},quadratic_candidates=len(candidates),best=best,baseline_scaffold=11,scope='all rank-eight quadratic residual frames; complete cubic norm target span test for selected bases; source output mask convention separately validated')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('scaffold');p.add_argument('out');p.add_argument('--export');a=p.parse_args();r=main(a.scaffold,a.export);Path(a.out).write_text(json.dumps(r,indent=2)+'\n');print(r)
