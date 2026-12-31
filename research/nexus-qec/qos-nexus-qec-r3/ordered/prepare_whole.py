"""Generate selected already-catalogued R2 component matrices using its actual BCH implementation."""
from pathlib import Path
import sys,json,hashlib,shutil,argparse
D=Path(__file__).parent;BASE=D.parent.parent;R2=BASE/'qos-nexus-qec-r2'/'extended';OUT=D/'output'/'whole';OUT.mkdir(exist_ok=True,parents=True)
sys.path.insert(0,str(BASE/'qos-nexus-qec'/'rate-bound'))
import bch_codes as bch
bch.PRIMITIVE.update({4:0x13,8:0x11d,9:0x211})
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main(seq):
 catalog=json.loads((R2/'search.json').read_bytes())['codes'];allowed={(a[0],a[1]):(a[2],a[3])for a in catalog}
 rows=[]
 for m,t in dict.fromkeys(seq):
  assert (m,t)in allowed;x=bch.code(m,t);assert (x['n'],x['k'])==allowed[m,t]
  tag=f'n{x["n"]}-t{t}';p=OUT/(tag+'-matrix.json');p.write_bytes(bch.canonical(x))
  if (R2/(tag+'-matrix.json')).exists():assert p.read_bytes()==(R2/(tag+'-matrix.json')).read_bytes()
  # Exact R2 certify.py decoder fixture layout (all logical supports transposed).
  f=OUT/(tag+'-decoder.txt')
  with f.open('w')as a:
   a.write(f'{x["n"]} {x["k"]} {t} {m} {x["primitive_polynomial"]}\n')
   for key in ('logical_X','logical_Z'):
    masks=[int(v,16)for v in x[key]]
    for i in range(x['n']):
     ls=[j for j,v in enumerate(masks)if v>>i&1];a.write(str(len(ls))+' '+' '.join(map(str,ls))+'\n')
  if (R2/(tag+'-decoder.txt')).exists():assert f.read_bytes()==(R2/(tag+'-decoder.txt')).read_bytes()
  rows.append({'tag':tag,'m':m,'t':t,'n':x['n'],'k':x['k'],'matrix_sha256':sha(p),'decoder_sha256':sha(f),'catalog_membership_verified':True,'exact_ancestor_matrix_reproduced':(R2/(tag+'-matrix.json')).exists(),'distance_lower':2*t+1})
 rec={'passed':True,'components':rows,'source_sha256':{'r1_bch_codes.py':sha(BASE/'qos-nexus-qec'/'rate-bound'/'bch_codes.py'),'r2_certify.py':sha(R2/'certify.py'),'r2_search.json':sha(R2/'search.json'),'r2_decode.cpp':sha(R2/'decode.cpp'),'prepare_whole.py':sha(D/'prepare_whole.py')},'scope':'existing R2 catalog component codes generated with actual frozen R1 BCH construction and R2 primitive polynomials/fixture layout; exact field/self-orthogonal logical pairing verified by construction; consecutive BCH roots certify distance via Vandermonde'}
 (OUT/'component-receipt.json').write_bytes(bch.canonical(rec));print(rec,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('sequence',nargs='+',help='m:t');a=p.parse_args();main([tuple(map(int,x.split(':')))for x in a.sequence])
