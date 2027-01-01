"""Generate exact base CSS matrices with pinned GTC geometry helpers; independent checks."""
from pathlib import Path
import sys,json,hashlib,subprocess
P=Path(__file__).parent;R=P.parents[1];G=R/'qos-nexus/repos/axiom-gtc';PIN='eed94a2069f0011530ac3030bf68c30ec777ab29'
sys.path.insert(0,str(G/'src'))
from axiom_gtc.sparse_geometry_qec import independent_rows,span_basis,insert,nullspace,distance_certificate
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rank(rows):
 basis={}
 for v in rows:
  while v:
   p=v.bit_length()-1
   if p not in basis:basis[p]=v;break
   v^=basis[p]
 return len(basis)
def parity(a,b):return (a&b).bit_count()&1
def check(c):
 n,k=c['n'],c['k'];sx,sz,lx,lz=(c[x]for x in ('sx','sz','lx','lz'))
 assert all(0<x<1<<n for x in sx+sz+lx+lz)
 assert rank(sx)==len(sx)and rank(sz)==len(sz)and n-len(sx)-len(sz)==k and len(lx)==len(lz)==k
 assert not any(parity(x,z)for x in sx for z in sz+lz)and not any(parity(x,z)for x in lx for z in sz)
 assert all(parity(x,z)==(i==j)for i,x in enumerate(lx)for j,z in enumerate(lz))
 return dict(commutation_pairs=len(sx)*len(sz),logical_pair_checks=k*k,logical_check_pairs=k*(len(sx)+len(sz)),rank_x=len(sx),rank_z=len(sz))
def hamming(m):
 n=2**m-1;H=[sum(1<<i for i in range(n)if (i+1)>>j&1)for j in range(m)];assert set(independent_rows(H))==set(H)
 basis=span_basis(H);lx=[]
 for x in nullspace(H,n):
  if insert(x,basis):lx.append(x)
 k=n-2*m;assert len(lx)==k;z0=lx.copy()
 mat=[sum(parity(x,z)<<j for j,z in enumerate(z0))|(1<<(k+i))for i,x in enumerate(lx)]
 for j in range(k):
  q=next(i for i in range(j,k)if mat[i]>>j&1);mat[j],mat[q]=mat[q],mat[j]
  for i in range(k):
   if i!=j and mat[i]>>j&1:mat[i]^=mat[j]
 lz=[]
 for j in range(k):
  v=0
  for i,z in enumerate(z0):
   if mat[i]>>(k+j)&1:v^=z
  lz.append(v)
 cert=distance_certificate(tuple(H),tuple(H),n,half=1);assert cert['lower']==3
 witness=7;assert all(not parity(witness,x)for x in H)and rank(H+[witness])==m+1
 c=dict(name='H'+str(m),n=n,k=k,sx=H,sz=H,lx=lx,lz=lz,distance_lower=[3,3],weight3_witness=witness,gtc_distance=cert)
 c['independent_checks']=check(c);return c
def compose(inner,outer):
 """Explicit small CSS tensor-concatenation; lane ordering inner logical then outer logical."""
 n0,k0,n1,k1=(inner['n'],inner['k'],outer['n'],outer['k'])
 c=dict(name=inner['name']+'_'+outer['name'],n=n0*n1,k=k0*k1)
 def lift(mask,word):return sum(word<<(j*n0)for j in range(n1)if mask>>j&1)
 for s,l in [('sx','lx'),('sz','lz')]:
  c[s]=[x<<(j*n0)for j in range(n1)for x in inner[s]]+[lift(x,word)for word in inner[l]for x in outer[s]]
  c[l]=[lift(x,word)for word in inner[l]for x in outer[l]]
 c['independent_checks']=check(c);return c
def run():
 assert subprocess.check_output(['git','-C',str(G),'rev-parse','HEAD'],text=True).strip()==PIN
 probe=json.loads((P/'gtc-probe.json').read_text());g=next(x for x in probe if x['name']=='k16');g['name']='GTC-k16';assert g['distance_X']['lower']==9 and g['distance_Z']['upper']==7;g['distance_lower']=[9,7];g['independent_checks']=check(g)
 base={c['name']:c for c in [hamming(m)for m in (3,5,6,7,8)]+[g]}
 examples=[compose(base['H3'],base['H5']),compose(base['H3'],g)]
 sources=[]
 for name in ['sparse_geometry_qec','multi_css_sector','css_code_sector','parity_k16_css64','highrate_css64','parity_highrate_css64','parity_ten_css64','parity_twelve_css64','parity_wide_css64','rank_exchange_css64','parity_adaptive_css64','external_bicycle_qec','binomial_bicycle_bound']:
  rel='src/axiom_gtc/'+name+'.py';path=G/rel
  assert path.read_bytes()==subprocess.check_output(['git','-C',str(G),'show',PIN+':'+rel])
  sources.append(dict(repository='psalmprax/axiom-gtc',revision=PIN,path=rel,sha256=sha(path)))
 out=dict(passed=True,sources=sources,base=base,explicit_small_combinations=examples,scope='Actual GTC finite CSS matrices and independent binary ranks, complete dual logical pairing, exact selected low-weight distance certificates. Larger Hamming concatenation matrices represented recursively; explicit small compositions rendered in this artifact.')
 (P/'matrices.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n')
 print([(k,c['n'],c['k'],c['distance_lower'])for k,c in base.items()]);print([(c['name'],c['n'],c['k'])for c in examples])
if __name__=='__main__':run()
