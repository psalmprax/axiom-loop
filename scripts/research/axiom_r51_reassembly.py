"""Truth-table subspace intersection for exact GF64 inverse reassembly.

All functions here are Boolean functions on the complete six-bit domain.
An output gate with one norm factor is useful if its truth vector belongs
 to span(scaffold, inverse output). Such vectors can be found by GF2 linear
algebra, not enumerating sampled truth values or a numerical fit.
"""
import argparse,json,time
from pathlib import Path
from axiom_r51_rank_escape import solve_basis,reduce_coord

def combine(forms,mask):
    z=0
    while mask:
        i=(mask&-mask).bit_length()-1;mask^=1<<i;z^=forms[i]
    return z

def tt(f):return sum(int(bool(f(x)))<<x for x in range(64))

def mul(a,b,poly):
    m=poly.bit_length()-1;v=0
    while b:
        if b&1:v^=a
        b>>=1;a<<=1
        if a>>m:a^=poly
    return v

def power(a,n,p):
    z=1
    while n:
        if n&1:z=mul(z,a,p)
        n>>=1;a=mul(a,a,p)
    return z

def dependencies(vs,base):
    # Return masks of linear combos of vs that reduce to zero modulo base.
    b={};out=[]
    for i,v in enumerate(vs):
        r,_=reduce_coord(v,base);w=1<<i
        while r:
            h=r.bit_length()-1
            if h not in b:b[h]=(r,w);break
            z,t=b[h];r^=z;w^=t
        if not r:out.append(w)
    return out

def search(data):
    inp=[tt(lambda x,j=j:x>>j&1)for j in range(6)];one=(1<<64)-1
    q=[combine(inp,a)&combine(inp,b)for a,b in data['quadratics']];signals=inp+q;known=[one]+signals
    ns=[combine(inp,a)&combine(known,b)for a,b in data['norm_gates']]
    norm=[combine(known+ns,m)for m in data['norm_outputs']]
    scaffold=[one]+signals+norm;S=solve_basis(scaffold)
    out=[tt(lambda x,j=j:power(x,62,data['modulus'])>>j&1)for j in range(6)]
    B=solve_basis(scaffold+out);target_rank=len(B)-len(S)
    candidates=[];census={}
    for t in (1,2,3):
        nr=combine(norm,t)
        vs=[f&nr for f in signals]
        dep=dependencies(vs,B);n=0
        for m in dep:
            product=combine(vs,m);r,_=reduce_coord(product,S)
            if r:candidates.append((m,t,product));n+=1
        census[t]=dict(intersection_nullity=len(dep),nonlinear_candidates=n)
    # Pick independent target quotient directions, preferably sparse controls.
    cb={};selected=[]
    for l,r,z in sorted(candidates,key=lambda x:(x[0].bit_count()+x[1].bit_count(),x[0],x[1])):
        v,_=reduce_coord(z,S);mask=v
        v,_=reduce_coord(v,cb)
        if v:
            cb[v.bit_length()-1]=(v,1<<len(selected));selected.append((l,r,z))
    # Reconstruct full outputs, including possible direct linear correction from scaffold.
    final_basis=solve_basis(scaffold+[z for l,r,z in selected]);output_masks=[]
    for v in out:
        r,m=reduce_coord(v,final_basis)
        if r:break
        output_masks.append(m)
    works=len(output_masks)==6
    result=dict(scaffold_rank=len(S),target_quotient_rank=target_rank,intersection_rank=len(cb),normalizer_product_candidates=census,selected_products=[(l,r)for l,r,z in selected],output_masks=output_masks,complete=works,baseline_reassembly_gates=9,proposed_reassembly_gates=len(selected)if works else None)
    if works:
        assert all(combine(scaffold+[z for l,r,z in selected],m)==v for m,v in zip(output_masks,out))
        result['all_64_exact']=True
    return result
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('scaffold',type=Path);p.add_argument('out',type=Path);a=p.parse_args();d=json.loads(a.scaffold.read_text());r=search(d);a.out.write_text(json.dumps(r,indent=2)+'\n');print(r)
