import ctypes as C, pathlib,json,math,random,hashlib
from fractions import Fraction
D=pathlib.Path(__file__).resolve().parent;L=C.CDLL(str(D/'libgrover.so'));U=C.c_uint32;I=C.c_int64;L.nx_demo_grover.argtypes=[C.POINTER(U),U,C.POINTER(I)];L.nx_demo_grover.restype=C.c_int32
S=10**9;rng=random.Random(920270112)
def rnd(f):return (2*f.numerator*S+f.denominator)//(2*f.denominator)
def analytical(n,k,t):return math.sin((2*t+1)*math.asin(math.sqrt(k/n)))**2
def classical(n,k,q):q=min(n,q);return Fraction(1)-Fraction(math.comb(n-k,q) if q<=n-k else 0,math.comb(n,q))
# Independent two-dimensional exact rational recurrence, not a basis loop.
def exact(n,k,t):
 a=b=Fraction(1) # initially uniform unnormalized amplitudes
 for _ in range(t):a,b=Fraction(n-2*k,n)*a+Fraction(2*(n-k),n)*b,-Fraction(2*k,n)*a+Fraction(n-2*k,n)*b
 assert k*a*a+(n-k)*b*b==n
 return a*a/n,b*b/n
rows=[];num=0;analytical_delta=0.0;dense_cases=0;wins=losses=ties=0
for q in range(1,7):
 n=1<<q
 for k in range(1,n+1):
  for t in range(11):
   marks=rng.sample(range(n),k);argv=[q,t,k,*marks];a=(U*len(argv))(*argv);o=(I*16)();assert L.nx_demo_grover(a,len(a),o)==0;ma,um=exact(n,k,t);mp=ma*k;up=um*(n-k);delta=abs(float(mp)-analytical(n,k,t));analytical_delta=max(analytical_delta,delta);assert delta<1e-12
   # Test full actual dense matrix multiplication for separate fresh marks,
   # including all iterations/selected size/marked counts and overshoot.
   if k in (1,max(1,n//3),n//2,n) and t in (0,1,3,7,10):
    import numpy as np
    v=np.ones(n,dtype=float)/math.sqrt(n);oracle=np.eye(n);oracle[marks,marks]=-1;diff=2*np.ones((n,n))/n-np.eye(n)
    for _ in range(t):v=diff@(oracle@v)
    oracle_prob=np.abs(v)**2;assert max(abs(float(ma if i in marks else um)-float(x)) for i,x in enumerate(oracle_prob))<1e-12;dense_cases+=1
   m=min(marks);u=min(set(range(n))-set(marks)) if k<n else -1
   probs=[ma if j in marks else um for j in range(n)];best=max(probs);idx=probs.index(best)
   expected=[n,k,t,t,rnd(mp),rnd(up),idx,rnd(best),m,rnd(ma),u,0 if u<0 else rnd(um),rnd(Fraction(k,n)),rnd(classical(n,k,t)),rnd(classical(n,k,t+1)),t+1]
   assert list(o)==expected,(q,k,t,list(o),expected);num+=1
   if mp>classical(n,k,t):wins+=1
   elif mp<classical(n,k,t):losses+=1
   else:ties+=1
   if (q,k,t) in [(2,1,1),(3,1,2),(4,1,3),(5,1,4),(6,1,6),(6,1,10),(6,32,1),(6,64,10)]:rows.append({'args':argv,'result':list(o)})
bad=[[],[1],[1,1],[1,1,1],[0,1,1,0],[7,1,1,0],[1,11,1,0],[1,1,0,0],[1,1,3,0,1,2],[1,1,2,0,0],[1,1,1,2],[1,1,1,0,1],[0xffffffff,0,1,0],[1,0xffffffff,1,0],[1,1,0xffffffff,0], [1,1,1]+[0]*65]
for v in bad:
 a=(U*max(1,len(v)))(*v);o=(I*16)(*([9191]*16));assert L.nx_demo_grover(a,len(v),o)!=0 and list(o)==[9191]*16
report={'schema':'nexus.r12.grover.v1','source_sha256':hashlib.sha256((D/'algorithm.rs').read_bytes()).hexdigest(),'artifact_sha256':hashlib.sha256((D/'libgrover.so').read_bytes()).hexdigest(),'exact_rational_cases':num,'fields_checked':num*16,'independent_dense_cases':dense_cases,'max_sin_formula_delta':analytical_delta,'negative_refusals':len(bad),'against_classical_q_queries':{'probability_wins':wins,'losses':losses,'ties':ties},'selected':rows,'scope':'bounded ideal mathematical Grover statevector; query comparison not device or runtime speed'};(D/'receipt.json').write_text(json.dumps(report,indent=2));print({k:v for k,v in report.items() if k!='selected'})
