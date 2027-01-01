import ctypes as C,pathlib,random,json,hashlib,math,time,statistics
from fractions import Fraction
D=pathlib.Path(__file__).resolve().parent;L=C.CDLL(str(D/'libgrover_r13.so'));U=C.c_uint32;I=C.c_int64;S=10**9
for f in (L.nx_demo_grover_opt,L.nx_demo_grover_r12):f.argtypes=[C.POINTER(U),U,C.POINTER(I)];f.restype=C.c_int32
L.nx_grover_batch.argtypes=[C.POINTER(U),U,C.POINTER(I),U,U];L.nx_grover_batch.restype=C.c_int32
rng=random.Random(920270113);exact_count=0;random_count=0;baseline_count=0;dense_count=0;ties=0;maxdelta=0;rows=[]
def roundp(f):return (2*f.numerator*S+f.denominator)//(2*f.denominator)
def classical(n,k,q):q=min(n,q);return Fraction(1)-Fraction(math.comb(n-k,q) if q<=n-k else 0,math.comb(n,q))
def compare(q,t,marks):
 global exact_count,baseline_count,ties,maxdelta,dense_count
 n=1<<q;k=len(marks);args=[q,t,k,*marks];a=(U*len(args))(*args);x=(I*16)();y=(I*16)();assert L.nx_demo_grover_r12(a,len(args),x)==0 and L.nx_demo_grover_opt(a,len(args),y)==0 and list(x)==list(y),(args,list(x),list(y));baseline_count+=1
 # Independent exact full Fraction statevector (neither implementation's scaled integer norm).
 z=[Fraction(1) for _ in range(n)];mm=set(marks)
 for _ in range(t):z=[-v if j in mm else v for j,v in enumerate(z)];mean=sum(z)/n;z=[2*mean-v for v in z]
 mass=[v*v/n for v in z];mp=sum(mass[j] for j in marks);u=min(set(range(n))-mm) if k<n else -1;best=max(mass);bi=mass.index(best);ties+=sum(v==best for v in mass)>1
 expected=[n,k,t,t,roundp(mp),roundp(1-mp),bi,roundp(best),min(marks),roundp(mass[min(marks)]),u,roundp(mass[u]) if u>=0 else 0,roundp(Fraction(k,n)),roundp(classical(n,k,t)),roundp(classical(n,k,t+1)),t+1];assert list(y)==expected;exact_count+=1;delta=abs(float(mp)-math.sin((2*t+1)*math.asin(math.sqrt(k/n)))**2);maxdelta=max(maxdelta,delta);assert delta<1e-12
 return args,list(y)
for q in range(1,7):
 n=1<<q
 for k in range(1,n+1):
  for t in range(11):compare(q,t,rng.sample(range(n),k))
for j in range(512):
 q=rng.randrange(1,7);n=1<<q;k=rng.randrange(1,n+1);t=rng.randrange(11);compare(q,t,rng.sample(range(n),k));random_count+=1
# Full exhaustive mark permutations for small domains, including exact ties and all-mark.
small_masks=0
for q in (1,2,3):
 n=1<<q
 for mask in range(1,1<<n):
  marks=[i for i in range(n) if mask>>i&1];rng.shuffle(marks)
  for t in (0,1,2,5,10):compare(q,t,marks);small_masks+=1
bad=[[],[1],[1,1],[1,1,1],[0,1,1,0],[7,1,1,0],[1,11,1,0],[1,1,0,0],[1,1,3,0,1,2],[1,1,2,0,0],[1,1,1,2],[1,1,1,0,1],[0xffffffff,0,1,0],[1,0xffffffff,1,0],[1,1,0xffffffff,0],[1,1,1]+[0]*65]
for v in bad:
 a=(U*max(1,len(v)))(*v)
 for f in (L.nx_demo_grover_r12,L.nx_demo_grover_opt):
  o=(I*16)(*([9191]*16));assert f(a,len(v),o)!=0 and list(o)==[9191]*16
# Fresh dense direct oracle matrices for probe points incl nonoptimal overshoot.
import numpy as np
for _ in range(105):
 q=rng.randrange(1,7);n=1<<q;k=rng.randrange(1,n+1);t=rng.randrange(11);marks=rng.sample(range(n),k);argv,receipt=compare(q,t,marks);z=np.ones(n,dtype=float)/np.sqrt(n);oracle=np.eye(n);oracle[marks,marks]=-1;diff=2*np.ones((n,n))/n-np.eye(n)
 for _ in range(t):z=diff@(oracle@z)
 assert abs(sum(abs(z[i])**2 for i in marks)-receipt[4]/S)<0.50001e-9;dense_count+=1
# Matched native full function, same compilation, alternating execution.
for q in range(1,7):
 N=1<<q
 for k in sorted(set([1,max(1,N//3),N//2,N])):
  for t in (0,1,3,6,10):
   marks=rng.sample(range(N),k);argv,want=compare(q,t,marks);a=(U*len(argv))(*argv);o=(I*16)();times=[[],[]];repeat=2000
   for j in range(9):
    for i in (0,1) if j%2==0 else (1,0):
     start=time.perf_counter_ns();assert L.nx_grover_batch(a,len(argv),o,repeat,i)==0;times[i].append((time.perf_counter_ns()-start)/repeat);assert list(o)==want
   old,new=map(statistics.median,times);rows.append({'q':q,'n':N,'k':k,'iterations':t,'r12_ns':old,'r13_ns':new,'speedup':old/new,'r12_state_i128_bytes':N*16,'r13_state_i128_bytes':2*16,'r12_diffuser_updates':N*t,'r13_diffuser_updates':(1 if k==N else 2)*t,'oracle_queries_both':t})
by_n={}
for q in range(1,7):
 for t in (0,1,3,6,10):
  rr=[x for x in rows if x['q']==q and x['iterations']==t];by_n[f'{1<<q}x{t}']=statistics.median(v['speedup'] for v in rr)
report={'schema':'nexus.r13.grover.quotient.v1','baseline_source_sha256':hashlib.sha256((D/'baseline.rs').read_bytes()).hexdigest(),'candidate_source_sha256':hashlib.sha256((D/'algorithm.rs').read_bytes()).hexdigest(),'artifact_sha256':hashlib.sha256((D/'libgrover_r13.so').read_bytes()).hexdigest(),'actual_exact_cases':exact_count,'exact_fields':exact_count*16,'r12_equivalence_cases':baseline_count,'fresh_random_marks':random_count,'small_exhaustive_masks_cases':small_masks,'dense_oracle_cases':dense_count,'tie_cases':ties,'sin_formula_max_error':maxdelta,'hostile_cases_each':len(bad),'timing_cases':len(rows),'timing_wins':sum(r['speedup']>1 for r in rows),'median_speedup':statistics.median(x['speedup'] for x in rows),'min_speedup':min(x['speedup'] for x in rows),'max_speedup':max(x['speedup'] for x in rows),'by_domain_rounds':by_n,'timings':rows};(D/'receipt.json').write_text(json.dumps(report,indent=2));print({k:v for k,v in report.items() if k not in ('timings','by_domain_rounds')});print('domain64 rounds',[(t,by_n[f'64x{t}']) for t in (0,1,3,6,10)])
