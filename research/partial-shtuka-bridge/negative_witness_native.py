"""Transfer old-chart universal first-pivot-zero host witnesses to actual R39+.
The host theorem is scoped to old R13 chart; actual R39+ behavior measured.
"""
from pathlib import Path
import sys,json,hashlib
import numpy as np
from build_frob import mul,fpower,sha
from covariance import native

def main():
 src,cand,witness,out=map(Path,sys.argv[1:]);words=json.loads(witness.read_text());anti=[1]
 for _ in range(4094):anti.append(mul(anti[-1],2))
 rng=np.random.default_rng(14010813);S=[];C=[];Y=[];meta=[]
 for i,w in enumerate(words):
  for k in range(12):
   e={int(j)*(1<<k)%4095:fpower(int(v),k)for j,v in w['word']};s=[0]*70
   for j,v in e.items():
    p=anti[j]
    for r in range(70):s[r]^=mul(p,v);p=mul(p,anti[j])
   for kind in ('random','single','zero'):
    m=rng.integers(0,4096,4095,dtype=np.int64)if kind=='random'else np.zeros(4095,np.int64)
    if kind=='single':j=next(iter(e));m[j]=e[j]&-e[j]
    S.append(s);C.append(m);Y.append(bool(sum((int(m[j])&v).bit_count()for j,v in e.items())%2));meta.append({'witness':i,'frob_power':k,'mask':kind})
 S,C,Y=np.array(S,np.int64),np.array(C,np.int64),np.array(Y,bool);res=[]
 for seed in (14010815,14010817):
  for path in (src,cand):
   q,b,a,p,T,ops,sec=native(path,S,C,seed);v=(q!=S).any(axis=1)|a.any(axis=0);raw=p^Y;cm=(b!=C).any(axis=1);union=v|raw|cm
   row={'seed':seed,'path':path.name,'sha256':sha(path),'value_errors':int(v.sum()),'raw_phase_errors':int(raw.sum()),'exclusive_phase_errors':int((raw&~v).sum()),'mask_errors':int(cm.sum()),'union':int(union.sum()),'union_indices':np.flatnonzero(union).tolist(),'value_indices':np.flatnonzero(v).tolist(),'ancilla_errors':int(a.any(axis=0).sum())};res.append(row);print(row,flush=True)
 out.write_text(json.dumps({'scope':'old R13 chart first-pivot-zero adversaries replayed on actual complete R39+ without assuming same extraction geometry','witness_sha256':sha(witness),'shots':len(Y),'meta':meta,'runs':res},indent=2)+'\n')
if __name__=='__main__':main()
