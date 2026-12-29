"""Search products after retaining three norm products instead of two mixed norm bits.

For every left parity, use exact linear elimination on right-product
residues modulo the inverse/scaffold span. A target-space product is then
certified on all 64 inputs. Six independent products attain the local
six-dimensional lower bound. Refusal is not a global circuit lower bound.
"""
from pathlib import Path
import argparse,json,time,itertools
from axiom_r51_reassembly import combine,tt,power
from axiom_r51_rank_escape import solve_basis,reduce_coord

def lut(b):
 return [[reduce_coord(v<<(8*k),b)[0]for v in range(256)]for k in range(8)]
def red(v,L):
 return L[0][v&255]^L[1][v>>8&255]^L[2][v>>16&255]^L[3][v>>24&255]^L[4][v>>32&255]^L[5][v>>40&255]^L[6][v>>48&255]^L[7][v>>56&255]
def main():
 p=argparse.ArgumentParser();p.add_argument('scaffold',type=Path);p.add_argument('out',type=Path);o=p.parse_args();start=time.monotonic();x=json.loads(o.scaffold.read_text())
 inp=[tt(lambda x,j=j:x>>j&1)for j in range(6)];one=(1<<64)-1
 q=[combine(inp,u)&combine(inp,v)for u,v in x['quadratics']];sig=inp+q;known=[one]+sig;ns=[combine(inp,u)&combine(known,v)for u,v in x['norm_gates']];nor=[combine(known+ns,m)for m in x['norm_outputs']];signals=sig+ns;base=[one]+signals;S=solve_basis(base);T=[tt(lambda v,j=j:power(v,62,x['modulus'])>>j&1)for j in range(6)];B=solve_basis(base+T);assert len(B)-len(S)==6
 LB,LS=lut(B),lut(S);candidate_space={};selected=[];searched=0;good=0
 # Low-weight parities first; exhaustive if not full rank.
 for w in range(1,len(signals)+1):
  for inds in itertools.combinations(range(len(signals)),w):
   l=sum(1<<i for i in inds);a=combine(signals,l);tested=searched+1;searched=tested
   vs=[a&b for b in signals];bs={}
   for i,z in enumerate(vs):
    v=red(z,LB);m=1<<i
    while v:
     h=v.bit_length()-1
     if h not in bs:bs[h]=(v,m);break
     t,k=bs[h];v^=t;m^=k
    if v:continue
    z=combine(vs,m);v=red(z,LS)
    if not v:continue
    good+=1;res,_=reduce_coord(v,candidate_space)
    if res:
     candidate_space[res.bit_length()-1]=(res,0);selected.append((l,m,z));print('rank',len(selected),'left',l,'right',m,'searched',searched,flush=True)
   if len(selected)==6:break
  if len(selected)==6:break
 result=dict(scaffold_rank=len(S),target_quotient_rank=6,left_parities_searched=searched,nonlinear_kernel_directions=good,intersection_rank=len(selected),products=[(a,b)for a,b,z in selected],complete=len(selected)==6,seconds=time.monotonic()-start)
 if len(selected)==6:
  sigs=base+[z for a,b,z in selected];F=solve_basis(sigs);masks=[]
  for v in T:r,m=reduce_coord(v,F);assert not r and combine(sigs,m)==v;masks.append(m)
  result.update(output_masks=masks,all_64_exact=True,baseline_reassembly_gates=9,new_reassembly_gates=6,local_lower_bound=6,extra_scaffold_bits=1)
 o.out.write_text(json.dumps(result,indent=2)+'\n');print(result)
if __name__=='__main__':main()
