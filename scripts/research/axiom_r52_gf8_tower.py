"""Generate exact six-bit GF8-tower inversion scaffold and the full
12-product output reference. All 64 input values are checked."""
from pathlib import Path
import argparse,json,itertools
from axiom_r51_reassembly import combine,tt,power
from axiom_r51_rank_escape import solve_basis,reduce_coord
from axiom_r52_frame_orbits import gf,canonical
def main(out):
    x=[tt(lambda x,j=j:x>>j&1)for j in range(6)]
    sub=[z for z in range(64)if power(z,8,67)==z]
    gen=next(z for z in sub if z not in (0,1));bs=[1,gen,gf(gen,gen)]
    assert len(solve_basis(bs))==3
    theta=next(z for z in range(64)if z not in sub)
    def coords(y):return reduce_coord(y,solve_basis(bs+[gf(theta,z)for z in bs]))[1]
    aa=[tt(lambda v,j=j:coords(v)>>j&1)for j in range(3)]
    bb=[tt(lambda v,j=j:coords(v)>>(3+j)&1)for j in range(3)]
    masks=[1,2,4,3,5,6];products=[combine(aa,m)&combine(bb,m)for m in masks]
    nor=[tt(lambda v,j=j:coords(power(v,9,67))>>j&1)for j in range(3)]
    base=[(1<<64)-1]+x+products;B=solve_basis(base);assert all(not reduce_coord(n,B)[0]for n in nor)
    np=[nor[i]&nor[j]for i,j in [(0,1),(0,2),(1,2)]]
    invnor=[tt(lambda v,j=j:coords(power(power(v,9,67),6,67))>>j&1)for j in range(3)]
    base+=np;B=solve_basis(base);assert all(not reduce_coord(n,B)[0]for n in invnor)
    # x^8's two GF8 coefficient vectors, conjugation is linear.
    y0=[tt(lambda v,j=j:coords(power(v,8,67))>>j&1)for j in range(3)]
    y1=[tt(lambda v,j=j:coords(power(v,8,67))>>(3+j)&1)for j in range(3)]
    # derive output masks by exact basis evaluation
    pm=[combine(y,m)&combine(invnor,m)for y in (y0,y1)for m in masks]
    tgt=[tt(lambda v,j=j:power(v,62,67)>>j&1)for j in range(6)]
    F=solve_basis(base+pm);assert all(not reduce_coord(n,F)[0]for n in tgt)
    E=solve_basis(base+tgt);rd=[r for r,m in solve_basis([reduce_coord(p,E)[0]for p in pm]).values()]
    data=dict(field_basis=bs,theta=theta,norm_products=products,norm= nor,norm_inverse_products=np,norm_inverse=invnor,scaffold=base[1:],baseline_reassembly=pm,target=tgt,
        baseline_masks=[reduce_coord(p,F)[1]for p in tgt],remaining_rank=len(E)-len(B),residual_rank=len(rd),residual_dirs=rd,all64_exact=True)
    Path(out).write_text(json.dumps(data,indent=2)+'\n');print({k:v for k,v in data.items()if k in ('field_basis','theta','remaining_rank','residual_rank','all64_exact')})
    Path(out).with_suffix('.tsv').write_text(' '.join(map(str,base[1:]+tgt+rd))+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('out');a=p.parse_args();main(a.out)
