"""Search all 2D subframes of the incumbent inverse reassembly residual.
For each frame, every left parity of the 16 scaffold signals is tested by
linear kernel extraction against the exact enlarged target truth-table span.
The resulting feasible product span is complete for that frame; recovery of
six inverse bits is verified on all 64 inputs. Not a global rank proof.
"""
from pathlib import Path
import argparse,json,time,itertools
from axiom_r51_reassembly import combine,tt,power
from axiom_r51_reassembly_free import lut,red
from axiom_r51_rank_escape import solve_basis,reduce_coord

def main():
 p=argparse.ArgumentParser();p.add_argument('scaffold',type=Path);p.add_argument('out',type=Path);o=p.parse_args();start=time.monotonic();x=json.loads(o.scaffold.read_text())
 inp=[tt(lambda x,j=j:x>>j&1)for j in range(6)];one=(1<<64)-1
 q=[combine(inp,u)&combine(inp,v)for u,v in x['quadratics']];sig=inp+q;known=[one]+sig;ns=[combine(inp,u)&combine(known,v)for u,v in x['norm_gates']];nor=[combine(known+ns,m)for m in x['norm_outputs']];signals=sig+nor;base=[one]+signals;S=solve_basis(base);T=[tt(lambda v,j=j:power(v,62,x['modulus'])>>j&1)for j in range(6)];B=solve_basis(base+T);assert len(B)-len(S)==6
 old=[combine(sig,l)&combine(nor,r)for l,r,w in x['reassembly']];rbase=solve_basis([reduce_coord(z,B)[0]for z in old]);dirs=list(v for v,m in rbase.values());assert len(dirs)==3
 rspan=[combine(dirs,m)for m in range(1,8)];frames=sorted({tuple(sorted((a,b,a^b)))for a,b in itertools.combinations(rspan,2)});assert len(frames)==7
 LS=lut(S);lefts=[(sum(1<<i for i in inds),)for w in range(1,17)for inds in itertools.combinations(range(16),w)];lefts=[(l,combine(signals,l))for l, in lefts];results=[];best=None
 for f in frames:
  E=solve_basis(base+T+list(f[:2]));LE=lut(E);chosen=[];cb={};tested=0
  for l,a in lefts:
   tested+=1;vs=[a&b for b in signals];bs={}
   for i,z in enumerate(vs):
    v=red(z,LE);m=1<<i
    while v:
     h=v.bit_length()-1
     if h not in bs:bs[h]=(v,m);break
     t,k=bs[h];v^=t;m^=k
    if v:continue
    z=combine(vs,m);v=red(z,LS)
    if not v:continue
    res,_=reduce_coord(v,cb)
    if res:cb[res.bit_length()-1]=(res,0);chosen.append((l,m,z))
   if len(chosen)==8:break
  sigs=base+[z for a,b,z in chosen];F=solve_basis(sigs);complete=all(not reduce_coord(v,F)[0]for v in T);r=dict(frame=f,parities_tested=tested,product_span_rank=len(chosen),complete=complete);results.append(r);print(r,flush=True)
  if complete:
   masks=[reduce_coord(v,F)[1]for v in T];assert all(combine(sigs,m)==v for m,v in zip(masks,T));best=dict(products=[(l,r)for l,r,z in chosen],output_masks=masks,gate_count=len(chosen),all_64_exact=True,frame=f);break
 out=dict(baseline_reassembly_gates=9,baseline_residual_rank=3,frames=results,best=best,seconds=time.monotonic()-start,scope='arbitrary scaffold parity products in seven fixed residual subframes');o.out.write_text(json.dumps(out,indent=2)+'\n');print(out)
if __name__=='__main__':main()
