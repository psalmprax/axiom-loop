"""Exact cubic norm synthesis screen with arbitrary affine combinations of
all 8 quadratics and 6 inputs, before inverse reconstruction."""
from pathlib import Path
import argparse,json,time
from axiom_r51_reassembly import combine,tt,power
from axiom_r51_reassembly_free import lut,red
from axiom_r51_rank_escape import solve_basis,reduce_coord
def main(scaffold):
    x=json.loads(Path(scaffold).read_text());inp=[tt(lambda x,j=j:x>>j&1)for j in range(6)];one=(1<<64)-1
    quad=[combine(inp,a)&combine(inp,b)for a,b in x['quadratics']];known=[one]+inp+quad
    ns=[combine(inp,u)&combine(known,v)for u,v in x['norm_gates']]
    norm=[combine(known+ns,m)for m in x['norm_outputs']]
    # Validate that the source's full inverse reassembly matches inverse GF64.
    nor=norm
    old=[combine(inp+quad,l)&combine(nor,r)for l,r,w in x['reassembly']]
    # Source reassembly term masks are output vectors; adjugate itself not in inverse outputs.
    rebuilt=[0]*6
    for (_,_,mask),z in zip(x['reassembly'],old):
        for j in range(6):
            if mask>>j&1:rebuilt[j]^=z
    target=[tt(lambda v,j=j:power(v,62,x['modulus'])>>j&1)for j in range(6)]
    assert rebuilt==target,'scaffold output convention'
    B=solve_basis(known);E=solve_basis(known+norm);rank=len(E)-len(B)
    L=lut(E);LB=lut(B);S={};selected=[];n=0;direct=0
    sig=inp+quad
    for m in range(1,1<<len(sig)):
        a=combine(sig,m);n+=1
        bs={}
        prods=[a&b for b in sig]
        for j,z in enumerate(prods):
            w=red(z,L);mask=1<<j
            while w:
                h=w.bit_length()-1
                if h not in bs:bs[h]=(w,mask);break
                t,k=bs[h];w^=t;mask^=k
            if w:continue
            val=combine(prods,mask);rr=red(val,LB)
            if not rr:continue
            direct+=1;k=reduce_coord(rr,S)[0]
            if k:S[k.bit_length()-1]=(k,0);selected.append((m,mask,val))
        if len(selected)==rank:break
    result=dict(target_rank=rank,parities_tested=n,direct_products=direct,attained_rank=len(selected),complete=len(selected)==rank,baseline_norm_gates=3,scaffold_inverse_64_exact=True)
    if len(selected)==rank:
        vals=known+[v for a,b,v in selected];F=solve_basis(vals);out=[reduce_coord(p,F)[1]for p in norm];assert [combine(vals,m)for m in out]==norm
        result.update(products=[(a,b)for a,b,v in selected],output_masks=out,all64_exact=True)
    return result
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('scaffold');p.add_argument('out');a=p.parse_args();r=main(a.scaffold);Path(a.out).write_text(json.dumps(r,indent=2)+'\n');print(r)
