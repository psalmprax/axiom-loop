"""Alternative GF64/GF8 tower, exact quadratic norm and reassembly.
GF64 element x has norm x^9 in unique GF8 subfield. Its inverse is
x^8 * (x^9)^6. Use arbitrary six-input quadratic factors, rather than
assuming the standard bilinear multiplication tensor is minimal.
"""
from pathlib import Path
import argparse,json,itertools,collections
from axiom_r51_reassembly import combine,tt,power
from axiom_r51_rank_escape import solve_basis,reduce_coord
from axiom_r52_adjugate import polar,truth_pol
from axiom_r52_frame_orbits import gf,canonical
def main():
    inp=[tt(lambda x,j=j:x>>j&1)for j in range(6)];one=(1<<64)-1
    # Subfield basis expressed as packed six-bit elements; choose independent.
    sub=[x for x in range(64)if power(x,8,67)==x]
    B=solve_basis(sub);assert len(B)==3
    coords={x:reduce_coord(x,B)[1]for x in sub}
    # solve_basis masks refer to original sub list, choose an explicit 3-vector basis.
    sb=[]
    for x in sub:
        if reduce_coord(x,solve_basis(sb))[0]:sb.append(x)
    assert len(sb)==3
    cb=solve_basis(sb);co=lambda x:reduce_coord(x,cb)[1]
    nor=[tt(lambda x,j=j:co(power(x,9,67))>>j&1)for j in range(3)]
    inv=[tt(lambda x,j=j:co(power(power(x,9,67),6,67))>>j&1)for j in range(3)]
    target=[truth_pol(x)for x in nor];T=solve_basis(target);r=len(T)
    forms={}
    for a in range(1,64):
        for b in range(a+1,64):
            p=polar(a,b)
            if p:forms.setdefault(p,(a,b))
    classes=collections.defaultdict(list)
    for p in forms:classes[reduce_coord(p,T)[0]].append(p)
    inside=classes[0];keys=sorted(k for k in classes if k)
    cands=[];hist=collections.Counter();visited=0
    for extra in range(3):
        frames=[()] if extra==0 else [(k,)for k in keys] if extra==1 else sorted({tuple(sorted((a,b,a^b)))for a,b in itertools.combinations(keys,2)})
        for f in frames:
            c=inside+[p for k in f for p in classes.get(k,[])]
            if len(c)<r+extra:continue
            R=solve_basis(c);rank=len(R);hist[(extra,rank)]+=1;visited+=1
            if rank>5 or any(reduce_coord(p,R)[0]for p in target):continue
            sel=[];bb={}
            for p in c:
                v,_=reduce_coord(p,bb)
                if v:bb[v.bit_length()-1]=(v,0);sel.append(forms[p])
            vals=[combine(inp,a)&combine(inp,b)for a,b in sel];F=solve_basis([one]+inp+vals)
            assert all(not reduce_coord(p,F)[0]for p in nor)
            cands.append(dict(terms=sel,output_masks=[reduce_coord(p,F)[1]for p in nor],truth_tables=vals))
        if cands:break
    # Independently check tower identity for all 64 inputs.
    assert all(gf(power(x,8,67),power(power(x,9,67),6,67))==power(x,62,67)for x in range(64))
    return dict(subfield_basis=sb,rank=r,inside=len(inside),residual_classes=len(keys),frames=visited,rank_hist={str(k):v for k,v in hist.items()},candidates=cands,all64_tower_identity=True,norm_truth=nor,inverse_norm_truth=inv)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('output');a=p.parse_args();r=main();Path(a.output).write_text(json.dumps(r,indent=2)+'\n');print({k:v for k,v in r.items()if k!='candidates'},'candidates',len(r['candidates']))
