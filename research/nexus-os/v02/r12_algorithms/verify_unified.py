import ctypes as C,pathlib,json,random,math,hashlib,itertools,struct,sys
import numpy as np
from fractions import Fraction
LIB=pathlib.Path(sys.argv[1]).resolve();OUT=pathlib.Path(sys.argv[2]);lib=C.CDLL(str(LIB));S=10**9;U=C.c_uint32;L=C.c_int64
class R(C.Structure):_fields_=[('version',U),('kind',U),('count',U),('reserved',U),('values',L*16)]
assert C.sizeof(R)==144
lib.nx_eval_algorithm.argtypes=[C.c_char_p,C.c_size_t,C.POINTER(R)];lib.nx_eval_algorithm.restype=U
kinds={'qft':(1,8),'qpe':(2,9),'grover':(3,16),'shor':(4,16),'vqe':(5,16),'qaoa':(6,12),'hhl':(7,16)}
rng=random.Random(920270119);counts={k:0 for k in kinds};fields=0;worst_vqe=0;worst_case=None;negative=0

def fix(x):return math.floor(x*S+0.5) if x>=0 else math.ceil(x*S-0.5)
def call(op,args):
 global fields
 src=('algorithm '+op+' '+' '.join(map(str,args))).encode();out=R();C.memset(C.byref(out),0xa5,C.sizeof(out));status=lib.nx_eval_algorithm(src,len(src),C.byref(out));assert status==0,(op,args,status);kind,count=kinds[op];assert (out.version,out.kind,out.count,out.reserved)==(1,kind,count,0) and all(v==0 for v in out.values[count:]);counts[op]+=1;fields+=count;return list(out.values[:count])
for n in range(1,9):
 for _ in range(25):
  N=2**n;x=rng.randrange(N);y=rng.randrange(N);inv=rng.randrange(2);v=call('qft',[n,x,inv,y]);z=np.exp((1-2*inv)*2j*np.pi*x*y/N)/np.sqrt(N);expect=[fix(z.real),fix(z.imag),fix(abs(z)**2),S,n,n*(n-1)//2,n//2,n];assert v==expect,(n,x,y,inv,v,expect)
for n in range(1,9):
 for i in range(26):
  N=2**n;den=rng.randrange(1,65537);num=rng.randrange(den)
  if i==0:den=2*N;num=2*rng.randrange(N)+1 # explicit half-bin ties
  v=call('qpe',[n,num,den]);x=np.arange(N);amp=np.exp(2j*np.pi*np.arange(N)*num/den);probs=abs(np.fft.fft(amp)/N)**2;peak=next(j for j,p in enumerate(probs) if p>=max(probs)-1e-13);nearest=((2*num*N+den)//(2*den))%N;expect=[peak,fix(probs[peak]),S,nearest,2*n,n+n*(n-1)//2,n//2,1,n+1];assert v==expect,(n,num,den,v,expect)
for i in range(180):
 q=rng.randrange(1,7);N=1<<q;k=rng.randrange(1,N+1);t=rng.randrange(11);marks=rng.sample(range(N),k);v=call('grover',[q,t,k,*marks]);p=math.sin((2*t+1)*math.asin(math.sqrt(k/N)))**2;assert abs(v[4]/S-p)<0.50001e-9;assert abs(v[5]/S-(1-p))<0.50001e-9;assert v[:4]==[N,k,t,t] and v[8]==min(marks) and v[15]==t+1 and v[12]==fix(k/N)
 # Own exact dense fraction recurrence for ties, all 16 integer fields.
 z=[Fraction(1) for _ in range(N)]
 for _ in range(t):z=[-a if j in marks else a for j,a in enumerate(z)];mean=sum(z)/N;z=[2*mean-a for a in z]
 mass=[a*a/N for a in z];mp=sum(mass[j] for j in marks);u=min(set(range(N))-set(marks)) if k<N else -1;rr=lambda f:(2*f.numerator*S+f.denominator)//(2*f.denominator);c=lambda k0:Fraction(1)-Fraction(math.comb(N-k,min(N,k0)) if min(N,k0)<=N-k else 0,math.comb(N,min(N,k0)));expect=[N,k,t,t,rr(mp),rr(1-mp),mass.index(max(mass)),rr(max(mass)),min(marks),rr(mass[min(marks)]),u,rr(mass[u]) if u>=0 else 0,rr(Fraction(k,N)),rr(c(t)),rr(c(t+1)),t+1];assert v==expect
# Shor independent residue-class interference, CF via exact Fraction and minimal modular-order oracle.
def cf_denominators(f):
 a,b=f.numerator,f.denominator;digits=[]
 while b:digits.append(a//b);a,b=b,a%b
 for i in range(1,len(digits)+1):
  q=Fraction(digits[i-1]);
  for x in reversed(digits[:i-1]):q=x+1/q
  yield q.denominator
for N in (15,21):
 for a in range(2,N):
  if math.gcd(a,N)!=1:continue
  r=next(i for i in range(1,N) if pow(a,i,N)==1)
  for t in (4,5,6):
   v=call('shor',[N,a,t]);M=2**t;res=[pow(a,x,N) for x in range(M)];probs=np.zeros(M)
   for w in set(res):probs+=abs(np.fft.fft(np.array([int(x==w) for x in res],dtype=float))/M)**2
   assert v[:4]==[N,a,t,M] and v[4]==next(i for i,p in enumerate(probs) if p>=max(probs)-1e-14) and v[5]==fix(probs[v[4]]) and v[13]==S and v[14]==(N-1).bit_length() and v[15]==sum(probs>1e-14)
   eligible=[j for j in range(M) if any(1<k<N and k%r==0 for k in cf_denominators(Fraction(j,M)))];om=sum(probs[j] for j in eligible);f=(0,0)
   if r%2==0:
    x=pow(a,r//2,N);p,q=math.gcd(x-1,N),math.gcd(x+1,N)
    if 1<p<N and 1<q<N and p*q==N:f=tuple(sorted((p,q)))
   positive=[j for j in eligible if probs[j]>1e-14]
   if positive:
    best=next(j for j in positive if probs[j]>=max(probs[i] for i in positive)-1e-14);assert v[6:11]==[best,fix(probs[best]),r,*f],(N,a,t,v,positive)
   else:assert v[6:11]==[-1,0,0,0,0]
   assert v[11:13]==[fix(om),fix(om if f!=(0,0) else 0)],(N,a,t,v,om)
# VQE independent exact-Hermitian diagonalization and returned parameter replay.
P=[np.eye(2),np.array([[0,1],[1,0]]),np.array([[0,-1j],[1j,0]]),np.diag([1,-1])]
for width in (1,2):
 for i in range(45):
  N=1<<width;k=rng.randrange(1,N*N+1);terms=[(j,rng.choice([z for z in range(-10000,10001,137) if z])) for j in rng.sample(range(N*N),k)];sweeps=rng.randrange(1,17);args=[width,sweeps,k]+[x for p in terms for x in p];v=call('vqe',args);A=np.zeros((N,N),complex)
  for op,c in terms:
   m=P[op&3] if width==1 else np.kron(P[(op>>2)&3],P[op&3]);A+=c/1000*m
  th=np.array(v[7:13])*2*np.pi/256;co=np.cos(th/2);si=np.sin(th/2)
  if width==1:z=np.array([co[0],si[0]*np.exp(1j*th[1])]);assert all(x==0 for x in v[9:13])
  else:z=np.array([co[0]*co[1],si[0]*co[2]*np.exp(1j*th[3]),co[0]*si[1]*np.exp(1j*th[4]),si[0]*si[2]*np.exp(1j*th[5])])
  E=float(np.vdot(z,A@z).real);eig=float(np.linalg.eigvalsh(A)[0]);worst_case=(args,v,E,eig) if E-eig>worst_vqe else worst_case;worst_vqe=max(worst_vqe,E-eig);assert abs(v[0]/S-E)<0.5001e-9 and v[1]==v[0]+100 and v[1]/S>=eig-1e-12 and v[2]==fix(A[0,0].real) and v[0]<=v[2] and v[3]==6+4*sweeps*(2 if width==1 else 6)*2 and v[4]==4*sweeps and v[5]==0 and v[6]==width and v[13]==sum(abs(c) for _,c in terms)*10**6 and v[14:]==[1,256],(width,terms,v,E,eig)
# QAOA dense direct matrix, all grid objectives on fresh bounded graphs.
for n in range(2,7):
 edges=list(itertools.combinations(range(n),2));N=2**n;labels=np.arange(N);dist=np.array([[(i^j).bit_count() for j in labels] for i in labels]);masks=set([1,(1<<len(edges))-1]);masks.update(rng.randrange(1,1<<len(edges)) for _ in range(8))
 for mask in sorted(masks):
  v=call('qaoa',[n,mask]);ee=[e for i,e in enumerate(edges) if mask>>i&1];cost=np.array([sum(((z>>i)^(z>>j))&1 for i,j in ee) for z in labels]);best=-1;best_pair=None;bp=None
  for g in range(16):
   z=np.exp(-1j*g*np.pi/8*cost)/np.sqrt(N)
   for b in range(8):
    beta=b*np.pi/8;M=np.cos(beta)**(n-dist)*(-1j*np.sin(beta))**dist;p=abs(M@z)**2;E=float(p@cost)
    if E>best+1e-12:best=E;best_pair=(g,b);bp=p
  assert bp is not None;opt=max(cost);mode=next(i for i,p in enumerate(bp) if p>=max(bp)-1e-12);expect=[n,len(ee),*best_pair,fix(best),int(opt),fix(sum(bp[cost==opt])),fix(best/opt),fix(len(ee)/2),mode,fix(bp[mode]),S];assert v==expect,(n,mask,v,expect)
# HHL all finite supported combinations through the integrated parser, independently solve complex Hermitian matrices.
H=np.array([[1,1],[1,-1]],complex)/np.sqrt(2);bases=[np.eye(2),H,np.diag([1,1j])@H];inputs=[np.array([1,0]),np.array([0,1]),np.array([1,1])/np.sqrt(2),np.array([1,-1])/np.sqrt(2),np.array([1,1j])/np.sqrt(2),np.array([1,-1j])/np.sqrt(2)]
for chart,U0 in enumerate(bases):
 for l0,l1 in itertools.product(range(1,4),repeat=2):
  A=U0@np.diag([l0,l1])@U0.conj().T
  for i,b in enumerate(inputs):
   v=call('hhl',[chart,l0,l1,i]);z=np.linalg.solve(A,b);p=float(np.vdot(z,z).real);z/=np.sqrt(p);zz=[fix(a) for x in z for a in (x.real,x.imag)];expect=[chart,l0,l1,i,fix(p),*zz,*zz,0,0,0];assert v==expect,(chart,l0,l1,i,v,expect)
# Malformed grammar and pointer validity checks, no dereference of invalid addresses.
bad=[b'',b'algorithm',b'qft 2 0 0 0',b'algorithm unknown 1',b'algorithm qft 2 0 0',b'algorithm qft 2 0 0 0 junk',b'algorithm qft 2 -1 0 0',b'algorithm qft 2 +1 0 0',b'algorithm qft 2 1.0 0 0',b'algorithm qft 2 0 0 0\x00',b'algorithm\x0bqft 2 0 0 0',b'algorithm qft 2 4294967296 0 0',b'algorithm qft 9 0 0 0',b'algorithm qpe 3 1 0',b'algorithm qpe 3 2 2',b'algorithm grover 3 3 2 1 1',b'algorithm grover 3 1 1 8',b'algorithm grover 3 1 1 0 1',b'algorithm shor 15 3 5',b'algorithm shor 17 2 4',b'algorithm vqe 1 1 1 1 -0',b'algorithm vqe 1 1 1 1 -10001',b'algorithm vqe 1 1 1 1 4294967295',b'algorithm vqe 1 1 2 1 -2 1 3',b'algorithm vqe 1 1 1 -1 10',b'algorithm vqe 1 1 1 1 -2147483649',b'algorithm qaoa 3 0',b'algorithm qaoa 3 8',b'algorithm hhl 3 1 2 0',b'algorithm hhl 1 0 2 0',b'algorithm hhl 0 1 2 1 2',b'algorithm qft 2 0 0 0'+b' '*961,b'algorithm grover '+ b'1 '*68]
for src in bad:
 out=R();C.memset(C.byref(out),0xa5,C.sizeof(out));assert lib.nx_eval_algorithm(src,len(src),C.byref(out))!=0 and bytes(out)==b'\xa5'*144,src;negative+=1
src=b'algorithm qft 2 0 0 0';out=R();C.memset(C.byref(out),0xa5,144);assert lib.nx_eval_algorithm(None,len(src),C.byref(out))!=0 and bytes(out)==b'\xa5'*144;negative+=1
assert lib.nx_eval_algorithm(src,len(src),None)!=0;negative+=1
mem=(C.c_uint64*20)();C.memset(mem,0xa5,C.sizeof(mem));outp=C.cast(C.byref(mem,1),C.POINTER(R));assert lib.nx_eval_algorithm(src,len(src),outp)!=0 and bytes(mem)==b'\xa5'*C.sizeof(mem);negative+=1
# Seeded hostile byte fuzz, guaranteed invalid tokens via NUL/high bytes.
seeds=[b'algorithm qft 4 2 1 5',b'algorithm qpe 3 2 7',b'algorithm grover 3 2 2 1 5',b'algorithm shor 21 2 5',b'algorithm vqe 2 3 2 7 -1001 15 213',b'algorithm qaoa 4 17',b'algorithm hhl 2 1 3 4']
fuzz_negative=0;fuzz_positive=0
for _ in range(512):
 src=rng.choice(seeds);j=rng.randrange(len(src)+1);src=src[:j]+bytes([rng.choice([0,127,128,255,1,11,12])])+src[j:];out=R();C.memset(C.byref(out),0xa5,C.sizeof(out));assert lib.nx_eval_algorithm(src,len(src),C.byref(out))!=0 and bytes(out)==b'\xa5'*144;fuzz_negative+=1
for _ in range(84):
 src=rng.choice(seeds);canonical=R();assert lib.nx_eval_algorithm(src,len(src),C.byref(canonical))==0
 mutated=rng.choice([b' ',b'\t',b'\r\n',b''])+b''.join(tok+(rng.choice([b' ',b'\t',b'\r\n',b'  \t'])) for tok in src.split());out=R();assert lib.nx_eval_algorithm(mutated,len(mutated),C.byref(out))==0 and bytes(out)==bytes(canonical);fuzz_positive+=1
# Positive whitespace and negative coefficients accepted via actual text parser.
src=b' \talgorithm\r\nvqe\t1 1 1 3 -1000 \n';out=R();assert lib.nx_eval_algorithm(src,len(src),C.byref(out))==0 and out.values[0]==-S and out.kind==5
# Explicitly replay worst sampled VQE case with longer admitted optimization.
args,v,E,eig=worst_case;long_args=list(args);long_args[1]=16;long=call('vqe',long_args);worst_details={'args':args,'energy':E,'ground':eig,'gap':E-eig,'longer_args':long_args,'longer_energy':long[0]/S,'longer_gap':long[0]/S-eig};assert long[0]<=v[0]
report={'schema':'nexus.r12.unified.audit.v1','lib_sha256':hashlib.sha256(LIB.read_bytes()).hexdigest(),'cases':counts,'fields_checked':fields,'negative_controls':negative,'seeded_invalid_byte_fuzz':fuzz_negative,'valid_whitespace_fuzz':fuzz_positive,'signed_vqe_whitespace_control':True,'worst_vqe_gap_retained':worst_vqe,'worst_vqe_details':worst_details,'scope':'host unified ABI + independent mathematical oracles, not firmware/hardware'};OUT.write_text(json.dumps(report,indent=2));print(report)
