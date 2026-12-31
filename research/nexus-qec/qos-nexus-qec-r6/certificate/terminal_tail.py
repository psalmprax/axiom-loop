"""Refine a sealed R5 complete-pair frontier tail using exact terminal-only norm.
No new physical graph or matching decoder; no need to replay finite recurrence.
The frontier total is algebraically recovered from sealed tail/factor.
"""
from pathlib import Path
from fractions import Fraction
import numpy as np
import hashlib,json,argparse,time
S=10**9;A=10**40
def h(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(prec,graph,L=128):
 t=time.perf_counter();p=json.loads(Path(prec).read_text());g=json.loads(Path(graph).read_text())
 assert p['passed'] and p['steps']%2==0 and p['optimized_native_X_reset_readout']
 assert p['new_graph_sha256']==h(graph) and p['r1_circuit_sha256']==g['circuit_sha256']
 assert (p['basis'],p['distance'],p['physical_qubits'])==(g['basis'],g['distance'],g['physical_qubits'])
 e=g['graph'];n=g['vertices'];u=np.array([v for a in e for v in a[:2]],np.int64);v=u.reshape(-1,2)[:,::-1].ravel()
 w=np.repeat(np.array([a[-1] for a in e],object),2);rev=np.arange(len(u))^1
 # R2 dominating factors exact recheck from q and integer matching weights.
 B=Fraction(101,100)
 for num,wt,top in {(a[3],a[4],a[5]) for a in e}:
  q=Fraction(num,g['edge_q_denominator']);a=B**wt
  f=(1-q)/a+q*a
  assert Fraction(top-1,S)<f<=Fraction(top,S)
 # exact upper terminal potential (initial terminal indicator)
 back=np.where(np.isin(v,g['boundary0']),np.array(A,dtype=object),0);acc=np.zeros(len(u),dtype=object)
 for _ in range(L):
  zz=back*w;sums=np.zeros(n,dtype=object);np.add.at(sums,u,zz)
  delta=sums[v]-zz[rev];assert min(delta)>=0
  back=(delta+S-1)//S;acc+=back
 a=Fraction(int(max(acc)),A);b=Fraction(int(max(back)),A)
 # Independently reverify R5 dominating 16-step norm factor, rather than trust it.
 norm=np.full(len(u),A,dtype=object);norms=[]
 for _ in range(16):
  zz=norm*w;sums=np.zeros(n,dtype=object);np.add.at(sums,u,zz)
  norm=(sums[v]-zz[rev]+S-1)//S;norms.append(Fraction(int(max(norm)),A))
 assert 0<norms[-1]<1
 factor=sum(norms)/(1-norms[-1]);assert factor==Fraction(p['tail_factor'])
 frontier=Fraction(p['tail_upper'])/factor
 assert frontier*A==int(frontier*A)
 focused_factor=a+b*factor
 oldtail=Fraction(p['tail_upper']);tail=min(oldtail,frontier*focused_factor)
 finite=Fraction(p['finite_upper']);upper=min(Fraction(1),finite+tail)
 assert upper<=Fraction(p['per_memory_upper'])
 return {**p,'r5_receipt_sha256':h(prec),'new_graph_sha256':h(graph),'certificate_variant':'focused-terminal-norm-R6','terminal_tail_steps':L,'terminal_potential_max':str(a),'terminal_last_vector_max':str(b),'focused_tail_factor':str(focused_factor),'old_unfocused_tail_upper':str(oldtail),'terminal_focused_tail_upper':str(frontier*focused_factor),'tail_upper':str(tail),'per_memory_upper':str(upper),'per_memory_upper_float_display':float(upper),'one_basis_10M_union_upper':str(min(Fraction(1),10_000_000*upper)),'target_5e_minus_31_pass':upper<Fraction(5,10**31),'source_sha256':h(__file__),'wall_seconds':time.perf_counter()-t,'scope':'Same sealed R5 actual optimized native RX/MRX circuit and projected integer weighted matching, same finite block path sum; exact terminal-focused continuation norm and residual, no device claim.'}
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('receipt',type=Path);p.add_argument('graph',type=Path);p.add_argument('--out',type=Path,required=True);p.add_argument('--steps',type=int,default=128);a=p.parse_args()
 r=run(a.receipt,a.graph,a.steps);a.out.write_text(json.dumps(r,sort_keys=True,indent=2));print(json.dumps(r))
