"""Finite Riemann-zero spectral experiment, not a proof of RH.

Compute selected numerical zeta zeros on critical line using mpmath. Compare
truncated explicit-formula prime-power counting approximation with equally
sized frequency controls. Test individual prime prediction and actual phase
truth positions separately; no inference from aggregate fit to arbitrary truth.
"""
from __future__ import annotations
import argparse,hashlib,io,json,math,random,time,zipfile
from pathlib import Path
import numpy as np
import mpmath as mp
def sieve(n):
 p=np.ones(n+1,bool);p[:2]=False
 for i in range(2,math.isqrt(n)+1):
  if p[i]:p[i*i::i]=False
 return p
def psi_table(n,p):
 mass=np.zeros(n+1,float)
 for prime in np.flatnonzero(p):
  j=int(prime)
  while j<=n:
   mass[j]+=math.log(prime)
   if j>n//prime:break
   j*=prime
 return np.cumsum(mass)
def explicit(x,t):
 x=np.asarray(x,float);t=np.asarray(t,float)
 a=np.zeros(x.shape,float)
 for v in t:
  a+=np.real(np.exp((.5+1j*v)*np.log(x))/(.5+1j*v))
 return x-2*a-math.log(2*math.pi)-.5*np.log1p(-x**-2)
def slope(x,t):
 x=np.asarray(x,float)
 z=np.zeros(x.shape,float)
 for v in t:z+=np.cos(v*np.log(x))
 return 1-2*z/np.sqrt(x)
def auc(y,s):
 y=np.asarray(y,bool);s=np.asarray(s,float)
 if not np.any(y) or np.all(y):return None
 order=np.argsort(s,kind='stable');a=s[order];yy=y[order];i=0;rank_sum=0.
 while i<len(a):
  j=i+1
  while j<len(a) and a[j]==a[i]:j+=1
  rank_sum+=(i+j+1)/2*np.count_nonzero(yy[i:j]);i=j
 k=int(y.sum());return float((rank_sum-k*(k+1)/2)/(k*(len(y)-k)))
def fit_metrics(pred,target):
 e=np.asarray(pred)-target
 return {'rmse':float(np.sqrt(np.mean(e*e))),'mae':float(np.mean(np.abs(e)))}
def zeros(count):
 mp.mp.dps=25;out=[]
 for j in range(1,count+1):
  z=mp.zetazero(j);out.append(float(z.imag))
 return out

def phase_tables(root):
 # Read actual frozen SCIENTIA phase truth tables from R5 independent controls.
 file=root/'standalone/r6-independent/r5-controls.zip'
 if not file.exists():
  file=root/'standalone/r6-independent/AXIOM-VQC-R5-independent-blind-verification.zip'
 with zipfile.ZipFile(file) as z:
  d=json.loads(z.read('synthesis-fixtures.json'))['phase']
 return [a for a in d if a['expected_admit']]

def main(root,out,count=36):
 t=time.monotonic();rng=np.random.default_rng(864021);zero=zeros(count)
 # Fixed controls: jitter inside local intervals and same-range uniform grid.
 t0=np.array(zero);spacing=np.r_[np.diff(t0),t0[-1]-t0[-2]]
 control=[np.maximum(.1,t0+rng.uniform(-1,1,count)*spacing*.5) for _ in range(20)]
 control+=[np.linspace(t0[0],t0[-1],count)]
 prime=sieve(120000+4096);psi=psi_table(len(prime)-1,prime)
 ranges=[(500,4000),(10000,30000),(50000,110000)]
 results=[]
 for a,b in ranges:
  x=np.arange(a,b,13,dtype=float)+.5;truth=psi[x.astype(int)]
  row={'range':[a,b],'aggregate_baseline':fit_metrics(x,truth),'zeta_aggregate':fit_metrics(explicit(x,t0),truth),
       'frequency_controls_rmse':[fit_metrics(explicit(x,c),truth)['rmse'] for c in control]}
  for width in (16,64,256):
   xx=np.arange(a,b-width,17,dtype=float)+.5;tt=psi[(xx+width).astype(int)]-psi[xx.astype(int)]
   pred=explicit(xx+width,t0)-explicit(xx,t0)
   row[f'window_{width}']={'baseline':fit_metrics(np.full(xx.shape,width),tt),'zeta':fit_metrics(pred,tt),'random_rmse':[fit_metrics(explicit(xx+width,c)-explicit(xx,c),tt)['rmse'] for c in control]}
  n=np.arange(a,b,dtype=int);score=explicit(n+.5,t0)-explicit(n-.5,t0);labels=prime[n]
  wheel=np.array([math.gcd(int(x),2*3*5*7*11*13)==1 for x in n],float)
  row['individual_prime']={'auc_zeta':auc(labels,score),'auc_wheel':auc(labels,wheel),'controls_auc':[auc(labels,explicit(n+.5,c)-explicit(n-.5,c)) for c in control],'prime_fraction':float(labels.mean())}
  results.append(row)
 # Phase truth: odd phase at raw basis integer index, no training or selection.
 phase=phase_tables(Path(root));rr=[]
 for a in phase:
  y=np.asarray(a['phases'])&1
  if y.min()==y.max():continue
  n=np.arange(2,2+len(y));score=explicit(n+.5,t0)-explicit(n-.5,t0)
  v=auc(y,score);p=auc(y,prime[n])
  null=[abs(auc(y,rng.permutation(score))-.5) for _ in range(100)]
  rr.append({'id':a['id'],'n':a['n'],'positions':len(n),'absolute_zeta_auc_deviation':abs(v-.5),'absolute_prime_auc_deviation':abs(p-.5),'null_mean_absolute_deviation':float(np.mean(null)),'null_ge_fraction':float(np.mean(np.asarray(null)>=abs(v-.5)))})
 result={'zero_count':count,'computed_zero_heights':zero,'mpmath_version':mp.__version__,'control_count':len(control),'seed':864021,'scope':'Truncated explicit formula for aggregate weighted prime-power counting, numerical model using selected computed critical-line zeros. Not evidence of all zeros, RH or truth-table prime indexing.','prime_results':results,'phase_truth_results':rr,'phase_summary':{'cases':len(rr),'mean_abs_zeta':float(np.mean([x['absolute_zeta_auc_deviation'] for x in rr])),'mean_abs_prime':float(np.mean([x['absolute_prime_auc_deviation'] for x in rr])),'mean_null':float(np.mean([x['null_mean_absolute_deviation'] for x in rr])),'cases_nominal_p_below_0_05':sum(x['null_ge_fraction']<.05 for x in rr)},'elapsed_s':time.monotonic()-t}
 Path(out).write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'prime_results':results,'phase_summary':result['phase_summary']},indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('root');p.add_argument('out');p.add_argument('--zeros',type=int,default=36);a=p.parse_args();main(a.root,a.out,a.zeros)
