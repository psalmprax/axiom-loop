"""Separate offline query-budget policy; never changes grover_opt's R12 API."""
import ctypes as C,pathlib,json,random
from fractions import Fraction
D=pathlib.Path(__file__).resolve().parent;L=C.CDLL(str(D/'libgrover_r13.so'));U=C.c_uint32;I=C.c_int64;L.nx_demo_grover_opt.argtypes=[C.POINTER(U),U,C.POINTER(I)];L.nx_demo_grover_opt.restype=C.c_int32;rng=random.Random(920270130)
rows=[];improve=ties=reduced=0
for q in range(1,7):
 n=1<<q
 for k in range(1,n+1):
  marks=rng.sample(range(n),k);a=b=Fraction(1);masses=[]
  for t in range(11):masses.append(k*a*a/n);a,b=Fraction(n-2*k,n)*a+Fraction(2*(n-k),n)*b,-Fraction(2*k,n)*a+Fraction(n-2*k,n)*b
  for budget in (1,3,6,10):
   t=masses.index(max(masses[:budget+1]));args=[q,t,k,*marks];arr=(U*len(args))(*args);out=(I*16)();assert L.nx_demo_grover_opt(arr,len(arr),out)==0
   best=masses[t];fixed=masses[budget];rounded=(2*best.numerator*10**9+best.denominator)//(2*best.denominator);assert out[4]==rounded and out[3]==t;improve+=best>fixed;ties+=best==fixed;reduced+=t<budget;rows.append({'q':q,'k':k,'budget':budget,'selected_iterations':t,'selected_probability_ppb':rounded,'fixed_budget_probability_ppb':(2*fixed.numerator*10**9+fixed.denominator)//(2*fixed.denominator)})
report={'scope':'separate offline exact known-mark-count iteration policy; classical selection cost not included in query count; no production ABI change','cases':len(rows),'success_improved':improve,'success_tied':ties,'queries_reduced':reduced,'rows':rows};(D/'budget.json').write_text(json.dumps(report,indent=2));print({k:v for k,v in report.items() if k!='rows'})
