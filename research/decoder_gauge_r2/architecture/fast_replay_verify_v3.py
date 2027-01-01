import json,numpy as np,hashlib,struct,mmap
from pathlib import Path
from gauge import A,D2,DUAL,trace,mul,div,R1,E,M,B
D=Path(__file__).parent;R=Path('best/root');r=json.loads((R/'fast-build-v3.json').read_text())
source=Path('best/assets/r39plus.kmb');candidate=R/'fast_adaptive_v3.kmb'
with candidate.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==r['candidate_sha256']
def decode(v):
 return np.array([np.sum((((v>>np.uint64(i))&1)<<(np.arange(v.shape[-1],dtype=np.uint64)[None,:])),axis=-1).astype('int64') for i in range(64)])
def checkpoint(t):return np.fromfile(D/f'fast-v3-{t}-bits.bin',dtype='uint64')
def phase(t):return decode(np.fromfile(D/f'fast-v3-{t}-phase.bin',dtype='uint64').reshape(70,12))
a=checkpoint(2953039);b=checkpoint(25476261);c=checkpoint(26199613);d=checkpoint(71863865)
assert np.array_equal(decode(a[:49140].reshape(4095,12)),R1)
mode=decode(b[np.array(r['mode']['mode_bits'])].reshape(1,-1))[:,0];cnt=decode(b[np.array(r['mode']['mode_count_bits'])].reshape(1,-1))[:,0]
hist=np.array([np.bincount(v,minlength=4096)for v in R1[:,69:]])
assert np.array_equal(mode,np.argmax(hist,axis=1));assert np.array_equal(cnt,hist.max(1))
raw=np.zeros((64,4095),dtype=np.int64);raw[:,69:]=D2[mul(B[None,69:],R1[:,69:]^mode[:,None])]
assert np.array_equal(decode(c[:49140].reshape(4095,12)),raw)
# Entire selector outputs, independent polynomial and determinant replay.
G=A.copy()
for x in A[:68]:G=mul(G,A^x)
base=np.sum(raw==0,axis=1);best=base.copy();args=np.zeros((64,2),dtype=np.int64)
for i,j in r['candidate_pairs']:
 det=mul(mul(G[i],G[j]),A[i]^A[j]);rhs_i,rhs_j=DUAL[raw[:,i]],DUAL[raw[:,j]]
 aa=div(mul(rhs_i,mul(G[j],A[j]))^mul(rhs_j,mul(G[i],A[i])),det);bb=div(mul(G[i],rhs_j)^mul(G[j],rhs_i),det)
 hit=np.sum((raw^D2[mul(aa[:,None],G[None,:])^mul(bb[:,None],mul(G,A)[None,:])])==0,axis=1)
 up=np.minimum(hit-68,16)>np.minimum(best-68,16);best[up]=hit[up];args[up,0]=aa[up];args[up,1]=bb[up]
sel=checkpoint(71806977);got_a=decode(sel[np.array(r['selector']['a_bits'])].reshape(1,-1))[:,0];got_b=decode(sel[np.array(r['selector']['b_bits'])].reshape(1,-1))[:,0];got_count=decode(sel[np.array(r['selector']['best_count_bits'])].reshape(1,-1))[:,0]
assert np.array_equal(got_a,args[:,0]) and np.array_equal(got_b,args[:,1]) and np.array_equal(got_count,np.minimum(best-68,16))
finalraw=raw^D2[mul(args[:,0,None],G[None,:])^mul(args[:,1,None],mul(A,G)[None,:])];assert np.array_equal(decode(d[:49140].reshape(4095,12)),finalraw)
# Verify ALL 64×4095 phase coefficients directly by evaluating literal phase mask as field polynomial.
# Difference input mask→final raw equals literal phase coefficient polynomial of degree≤70.
coeff=DUAL[phase(71863865)];value=np.zeros_like(finalraw)
for k in range(69,-1,-1):value=mul(value,A[None,:])^coeff[:,k,None]
value=mul(value,A[None,:]);assert np.array_equal(M^D2[value],finalraw)
# Independently verify literal retained source sections (each column, exact byte hashes).
def sections(m):
 p=104
 for _ in range(struct.unpack_from('<I',m,28)[0]):k,n=struct.unpack_from('<QQ',m,p);assert k==0;p+=16+n
 rend=p;sec={}
 while p<len(m):k,n=struct.unpack_from('<QQ',m,p);p+=16;sec[k]=(p,n);p+=n
 return rend,sec
def idx(op,cut):
 a=op[:cut];u=int(np.count_nonzero((a&48)==48));v=int(np.count_nonzero((a&48)==32));w=int(np.count_nonzero((a&48)==16));x=int(np.count_nonzero(a&64));y=int(np.count_nonzero(a&128));return [0,cut,4*u,4*u,4*u,4*v,4*v,4*w,4*x,4*y]
with source.open('rb')as f,candidate.open('rb')as g,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)as sm,mmap.mmap(g.fileno(),0,access=mmap.ACCESS_READ)as cm:
 sr,ss=sections(sm);cr,cs=sections(cm);assert sm[104:sr]==cm[104:cr]
 so=np.frombuffer(sm,dtype='u1',offset=ss[1][0],count=ss[1][1]);co=np.frombuffer(cm,dtype='u1',offset=cs[1][0],count=cs[1][1]);n=len(co)
 byte_checks=0
 for src0,src1,dst0,dst1 in ((0,2854759,98280,2953039),(110330467,160865761,71863865,71863865+160865761-110330467),(161249154,161250044,n-890,n)):
  x0,x1,y0,y1=idx(so,src0),idx(so,src1),idx(co,dst0),idx(co,dst1)
  for k in range(1,10):
   assert x1[k]-x0[k]==y1[k]-y0[k]
   a,b=ss[k][0]+x0[k],cs[k][0]+y0[k];z=x1[k]-x0[k]
   for off in range(0,z,2<<20):sz=min(2<<20,z-off);assert sm[a+off:a+off+sz]==cm[b+off:b+off+sz];byte_checks+=sz
 del so,co
res={'passed':True,'candidate_sha256':r['candidate_sha256'],'actual_literal_mask_lanes':64,'fixed_normalized_words':R1.size,'exact_mode_matches':64,'exact_mode_count_matches':64,'raw_after_mode_words':raw.size,'selected_2D_matches':64,'actual_post_gauge_phase_coefficient_evaluations':finalraw.size,'exact_retained_source_bytes':byte_checks,'baseline_fixed1D_zero_total':int(base.sum()),'final_twoD_zero_total':int(best.sum()),'selected_twoD_wins':int((best>base).sum()),'selected_twoD_extra_cells':int((best-base).sum())}
(D/'fast-replay-v3-receipt.json').write_text(json.dumps(res,indent=2));print(json.dumps(res,indent=2))
