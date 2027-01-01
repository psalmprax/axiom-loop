"""Finite rounded walk certificate with independent randomized integer secondary MWPM weights."""
from fractions import Fraction
from pathlib import Path
import argparse,hashlib,json
import numpy as np
from graph_bound import make_circuit,graph_from_dem
from graph_tight import ceilfrac, upper_decimal

# Use higher fixed point precision than R1 and outward-rounded rational weights.
S=10**16; Q=10**4; M=64
def count_bound(c,d,edges,t,K=31):
    N=c.num_detectors;last=max(v for _,v,*_ in edges)+1
    ends=np.array([(u,v) for u,v,*_ in edges],np.int64)
    src=ends.reshape(-1);dst=ends[:,::-1].reshape(-1);rev=np.arange(len(src))^1
    p0=np.repeat(np.array([ceilfrac((1-p)/t,Q) for _,_,_,p,_ in edges],np.int64),2)
    p1=np.repeat(np.array([ceilfrac(p*t,Q) for _,_,_,p,_ in edges],np.int64),2)
    w=p0+p1
    s0=np.repeat(np.array([v>=N and l==1 for u,v,l,p,k in edges]),2)&(src>=N)
    s1=np.repeat(np.array([v>=N and l==0 for u,v,l,p,k in edges]),2)&(dst>=N)
    # S divisible by Q, perform exact division before multiplying.
    assert S%Q==0 and int(w.max())*(S//Q)<2**63
    x=np.stack((np.where(s0,p0*(S//Q),0),np.where(s0,p1*(S//Q),0)))
    # Aggregate tail states independently to avoid multiplying rounding
    # floor by number of possible error counts.
    ag=x.sum(axis=0)
    sums=[0]*last
    for v,z in zip(src,w):sums[int(v)]+=int(z)
    r=Fraction(max(sums[int(v)]-int(z) for v,z in zip(src,w)),Q);assert r<1
    terms=[]
    for l in range(1,K+1):
        mass=[sum(map(int,z)) for z in x[:,s1]]
        if l<d:assert not any(mass)
        else:
            term=Fraction(0)
            for k in range((l+1)//2,l+1):
                factor=Fraction(M+1,2*M) if 2*k==l else 1
                term+=factor*Fraction(mass[k],S*t**(2*k-l))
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
        assert int(ag.max())*6<2**63
        sa=np.zeros(last,np.int64);np.add.at(sa,dst,ag)
        va=sa[src]-ag[rev];assert (va>=0).all()
        assert int(va.max())*int(w.max())+Q<2**63
        ag=(va*w+Q-1)//Q
    finite=sum(x[1] for x in terms)
    terminal_mass=Fraction(sum(map(int,ag)),S)
    tail=terminal_mass*r/(1-r);total=finite+tail
    return {'t':t,'K':K,'fixedpoint_state_scale':S,'fixedpoint_weight_scale':Q,'r_upper':upper_decimal(r),
       'secondary_random_range':M,'tie_probability_upper':str(Fraction(M+1,2*M)),
       'finite_upper':upper_decimal(finite),'tail_upper':upper_decimal(tail),'per_logical_upper':upper_decimal(total),
       'joint_one_basis_100k_upper':upper_decimal(min(1,100000*total)),
       'joint_one_basis_10m_upper':upper_decimal(min(1,10000000*total)),
       'term_uppers':[[l,upper_decimal(u)] for l,u in terms],
       'exact_sha256':hashlib.sha256(f'{total.numerator}/{total.denominator}'.encode()).hexdigest()},total

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--out',type=Path,required=True);a.add_argument('--distances',nargs='+',type=int,default=[9,11,13,15]);args=a.parse_args()
    rows=[]
    for d in args.distances:
        vals=[]
        for basis in 'xz':
            c=make_circuit(basis,d);_,edges,_=graph_from_dem(c)
            trials=[count_bound(c,d,edges,t) for t in (24,28,32,40,48,56)]
            best,val=min(trials,key=lambda p:p[1]);vals.append(val)
            row={'basis':basis,'distance':d,'qubits':len(c.get_final_qubit_coordinates()),'edges':len(edges),'best':best,'trials':[p[0] for p in trials]}
            rows.append(row);print(basis,d,best['joint_one_basis_10m_upper'],best['t'],flush=True)
        for n in (100000,10000000):
            q=n*sum(vals); rows[-1][f'joint_both_{n}_upper']=upper_decimal(q);rows[-1][f'joint_both_{n}_admitted']=q<Fraction(1,2000)
        print(d,rows[-1]['joint_both_10000000_upper'],flush=True)
    args.out.write_text(json.dumps({'scope':'Same independent graphlike memory model, cardinality-first randomized secondary integer MWPM. Bound averages over random tie weights independent of errors. Outward-rounded nonbacktracking walk counts include the exact joint tie probability upper.','rows':rows},indent=2)+'\n')
