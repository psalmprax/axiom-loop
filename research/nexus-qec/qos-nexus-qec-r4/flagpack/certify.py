from pathlib import Path
import sys,json,hashlib,math,shutil
from fractions import Fraction as F
D=Path(__file__).parent;R=D.parent.parent
sys.path.insert(0,str(R/'qos-nexus-qec/rate-bound'));import bch_codes as bch
sys.path.insert(0,str(D.parent/'erasure'));import bound
bch.PRIMITIVE.update({9:0x211,11:0x805})
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rat(x):return {'numerator':x.numerator,'denominator':x.denominator}
def main():
 p=D.parent/'erasure/bound.json';parent=json.loads(p.read_bytes());row=parent['rows'][0];assert row['inner']['n']==511 and row['inner']['t']==15
 selected=json.loads((D/'search-small.json').read_text())['selected'];assert len(selected['tiles'])==29 and all(t[3]==[[511,241,15],[2047,1431,28]] for t in selected['tiles'])
 for ext in ('matrix.json','decoder.txt'):
  src=R/'qos-nexus-qec-r3/block'/('n511-t15-'+ext);shutil.copyfile(src,D/src.name)
 x=bch.code(11,28);assert x['n']==2047 and x['k']==1431;tag='n2047-t28';path=D/(tag+'-matrix.json');path.write_bytes(bch.canonical(x))
 with (D/(tag+'-decoder.txt')).open('w')as f:
  f.write(f'{x["n"]} {x["k"]} {x["t"]} {x["m"]} {x["primitive_polynomial"]}\n')
  for key in ('logical_X','logical_Z'):
   masks=[int(v,16) for v in x[key]]
   for i in range(x['n']):
    ls=[j for j,v in enumerate(masks) if v>>i&1];f.write(str(len(ls))+' '+' '.join(map(str,ls))+'\n')
 total=bound.frac(row['inner_any_bad_upper']);silent=bound.frac(row['inner_silent_upper']);scale=bound.S
 qt=bound.outer_tail(2047,28,bound.ceil(total),bound.ceil(silent));Q=F(qt,scale);n=511*2047;k=241*1431;tiles=29;capacity=k*tiles;data=n*tiles;physical=2*data-capacity;target=F(1,10**23);joint=2*tiles*Q
 assert joint<=target and physical==50667727 and capacity>=10000000
 r={'passed':True,'scope':'Same ideal R3 endpoint 13 independent data-noise windows and terminal readout, actual detected BDD rejects are outer erasure flags. Silent errors cost2, erasures cost1. No hidden truth flags, no full circuit noise or live quantum memory.','problem_id':json.loads((D.parent/'campaign.json').read_text())['problem_id'],'erasure_parent_bound_sha256':sha(p),'inner_matrix_sha256':sha(D/'n511-t15-matrix.json'),'inner_decoder_text_sha256':sha(D/'n511-t15-decoder.txt'),'outer_matrix_sha256':sha(path),'outer_decoder_text_sha256':sha(D/(tag+'-decoder.txt')),'bound_formula_sha256':sha(D.parent/'erasure/bound.py'),'screen_sha256':sha(D/'search-small.json'),'inner':{'n':511,'k':241,'t':15},'outer':{'n':2047,'k':1431,'t':28},'tiles':tiles,'logical_target':10000000,'capacity':capacity,'data':data,'ancillas':data-capacity,'physical':physical,'any_bad_upper':rat(total),'silent_upper':rat(silent),'outer_bad_upper':rat(Q),'joint_upper':rat(joint),'full_padded_upper':rat(joint),'joint_percent':float(100*joint),'target_upper':rat(target),'native_threshold':254923820937480855,'whole_block':True,'distance_product_lower':31*57,'correctable_supports_outer':str(sum(math.comb(2047,t)for t in range(29)))}
 (D/'certificate.json').write_bytes(bch.canonical(r));lines=[str(tiles)];remaining=10000000
 for j in range(tiles):
  want=min(remaining,k);remaining-=want;lines.append(f'2 {want} n511-t15 n2047-t28')
 assert remaining==0;(D/'manifest.txt').write_text('\n'.join(lines)+'\n');print('exact joint',float(joint),'percent',float(100*joint),'physical',physical,flush=True)
if __name__=='__main__':main()
