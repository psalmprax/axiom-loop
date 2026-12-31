"""Refined tilted-count DP: count exact error multiplicities along overcounted walks."""
import argparse,json,hashlib
from pathlib import Path
from fractions import Fraction
import numpy as np
from graph_bound import make_circuit,graph_from_dem
from graph_tight import ceilfrac,upper_decimal

S=10**16; Q=1000

def count_bound(c,d,edges,t,K=31):
    # Tilt each edge by t for fault, 1/t for no fault. Undo at terminal
    # according to actual number of faults, not simply >= threshold.
    N=c.num_detectors;last=max(v for _,v,*_ in edges)+1
    ends=np.array([(u,v) for u,v,*_ in edges],np.int64)
    src=ends.reshape(-1);dst=ends[:,::-1].reshape(-1);rev=np.arange(len(src))^1
    p0=np.repeat(np.array([ceilfrac((1-p)/t,Q) for _,_,_,p,_ in edges],np.int64),2)
    p1=np.repeat(np.array([ceilfrac(p*t,Q) for _,_,_,p,_ in edges],np.int64),2)
    w=p0+p1
    s0=np.repeat(np.array([v>=N and l==1 for u,v,l,p,k in edges]),2)&(src>=N)
    s1=np.repeat(np.array([v>=N and l==0 for u,v,l,p,k in edges]),2)&(dst>=N)
    assert int(w.max())*S+Q<2**63
    x=np.stack((np.where(s0,(p0*S+Q-1)//Q,0),np.where(s0,(p1*S+Q-1)//Q,0)))
    sums=[0]*last
    for v,z in zip(src,w):sums[int(v)]+=int(z)
    r=Fraction(max(sums[int(v)]-int(z) for v,z in zip(src,w)),Q);assert r<1
    terms=[]
    for l in range(1,K+1):
        mass=[sum(map(int,z)) for z in x[:,s1]]
        if l<d:assert not any(mass)
        else:
            term=sum(Fraction(mass[k],S*t**(2*k-l)) for k in range((l+1)//2,l+1))
            terms.append((l,term))
        if l==K:break
        assert int(x.max())*6<2**63
        sums=np.zeros((len(x),last),np.int64)
        for j in range(len(x)):np.add.at(sums[j],dst,x[j])
        y=sums[:,src]-x[:,rev]
        assert (y>=0).all()
        assert int(y.max())*int(w.max())+Q<2**63
        z=np.zeros((len(x)+1,len(src)),np.int64)
        z[:-1]+=y*p0
        z[1:]+=y*p1
        x=(z+Q-1)//Q
    finite=sum(x[1] for x in terms)
    terminal_mass=Fraction(sum(sum(map(int,z)) for z in x),S)
    tail=terminal_mass*r/(1-r);total=finite+tail
    return {'t':t,'K':K,'fixedpoint_state_scale':S,'fixedpoint_weight_scale':Q,'r_upper':upper_decimal(r),
       'finite_upper':upper_decimal(finite),'tail_upper':upper_decimal(tail),'per_logical_upper':upper_decimal(total),
       'joint_one_basis_upper':upper_decimal(min(1,100000*total)),
       'joint_two_basis_sufficient':200000*total<Fraction(1,2000),
       'term_uppers':[[l,upper_decimal(u)] for l,u in terms],
       'exact_sha256':hashlib.sha256(f'{total.numerator}/{total.denominator}'.encode()).hexdigest()},total
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--out',type=Path,required=True);a.add_argument('--distances',nargs='+',type=int,default=[9,11,13]);args=a.parse_args()
    rows=[]
    for basis in 'xz':
        for d in args.distances:
            c=make_circuit(basis,d);_,edges,_=graph_from_dem(c)
            trials=[count_bound(c,d,edges,t) for t in (16,20,24,28,32,40)]
            best,val=min(trials,key=lambda p:p[1]);row={'basis':basis,'distance':d,'qubits':len(c.get_final_qubit_coordinates()),'best':best,'trials':[p[0] for p in trials]}
            rows.append(row);print(basis,d,best['joint_one_basis_upper'],best['joint_two_basis_sufficient'],best['t'],flush=True)
    args.out.write_text(json.dumps({'scope':'Fixed-point outward-rounded exact-count tilted path bound, same independent graphlike memory model, same uniform-weight MWPM. Includes all nonbacktracking walks (overcounts simple paths).','rows':rows},indent=2)+'\n')
