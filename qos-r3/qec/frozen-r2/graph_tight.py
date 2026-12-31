"""Certified weighted nonbacktracking walk bound with outward integer rounding."""
import argparse,collections,hashlib,json
from fractions import Fraction
from pathlib import Path
import numpy as np
from graph_bound import make_circuit,graph_from_dem,prove

S=10**15
Q=10**4

def ceilfrac(x,scale):
    return (x.numerator*scale+x.denominator-1)//x.denominator

def upper_decimal(x):
    v=ceilfrac(x,10**30)
    return f'{v//10**30}.{v%10**30:030}'

def tighter(c,d,edges,t,K=45):
    # two directed copies per edge; states count all nonbacktracking walks (even repeated edges)
    N=c.num_detectors;last=max(v for _,v,*_ in edges)+1
    endpoints=np.array([(u,v) for u,v,*_ in edges],np.int64)
    src=endpoints.reshape(-1)
    dst=endpoints[:,::-1].reshape(-1)
    rev=np.arange(len(src),dtype=np.int64)^1
    w_exact=[(1-p)/t+t*p for _,_,_,p,_ in edges]
    ws=np.repeat(np.array([ceilfrac(w,Q) for w in w_exact],dtype=np.int64),2)
    boundary_src=np.repeat(np.array([v>=N and l==1 for u,v,l,p,k in edges]),2)&(src>=N)
    boundary_dst=np.repeat(np.array([v>=N and l==0 for u,v,l,p,k in edges]),2)&(dst>=N)
    # Ensure fixed-point arithmetic cannot wrap before evaluating the array.
    assert int(ws.max())*S+Q<2**63
    x=np.where(boundary_src,(ws*S+Q-1)//Q,0)
    r_num=0
    sums=[0]*last
    for v,w in zip(src,ws):sums[int(v)]+=int(w)
    r_num=max(sums[int(v)]-int(w) for v,w in zip(src,ws))
    r=Fraction(r_num,Q);assert r<1
    terms=[]
    for l in range(1,K+1):
        # finite exact upper of accepted walks at length l
        ends=sum(map(int,x[boundary_dst]))
        if l<d:assert ends==0,(l,d)
        if l>=d:terms.append((l,ends))
        if l==K:break
        sums=np.zeros(last,dtype=np.int64)
        # no sum overflow: at most 6 incoming edges per actual vertex 
        assert int(x.max())*6<2**63
        np.add.at(sums,dst,x)
        v=sums[src]-x[rev];assert (v>=0).all()
        assert int(v.max())*int(ws.max())+Q<2**63
        x=(v*ws+Q-1)//Q
    finite=Fraction(sum(v for l,v in terms),S)
    # Tail upper from all state weights at length K; all continuations counted.
    terminal_mass=Fraction(sum(map(int,x)),S)
    tail=terminal_mass*r/(1-r)
    total=finite+tail
    return {'t':t,'K':K,'fixedpoint_state_scale':S,'fixedpoint_weight_scale':Q,'r_upper':upper_decimal(r),
       'finite_upper':upper_decimal(finite),'tail_upper':upper_decimal(tail),'per_logical_upper':upper_decimal(total),
       'joint_one_basis_upper':upper_decimal(min(1,100000*total)),
       'terms':terms,'terminal_mass_scaled':sum(map(int,x)),
       'joint_two_basis_sufficient':200000*total<Fraction(1,2000),
       'exact_sha256':hashlib.sha256(f'{total.numerator}/{total.denominator}'.encode()).hexdigest()},total

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--out',type=Path,required=True);a.add_argument('--distances',nargs='+',type=int,default=[11,13,15,17,19,21]);args=a.parse_args()
    rows=[]
    for basis in 'xz':
        for d in args.distances:
            c=make_circuit(basis,d)
            _,edges,_=graph_from_dem(c)
            trials=[tighter(c,d,edges,t) for t in (16,20,24,28,32,40)]
            best,val=min(trials,key=lambda p:p[1]);row={'basis':basis,'distance':d,'qubits':len(c.get_final_qubit_coordinates()),'best':best,'trials':[p[0] for p in trials]}
            rows.append(row);print(basis,d,best['joint_one_basis_upper'],best['joint_two_basis_sufficient'],best['t'],flush=True)
    args.out.write_text(json.dumps({'scope':'Fixed-point outward-rounded bound, same independent graphlike memory model, same uniform-weight MWPM. Includes all nonbacktracking walks, superset of distinct-edge logical paths.','rows':rows},indent=2)+'\n')
