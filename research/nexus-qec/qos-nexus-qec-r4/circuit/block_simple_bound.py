"""R4 exact block triangle exclusion for R3 paired occupancy bound.

Independent one-hot location indicators are negatively associated. OR
occupancy for disjoint edges preserves this property, so group adjacent
witness-path edges into disjoint pairs, upper-bound the joint Markov moment
by product of exact paired occupancy moments. Exact sparse per-location
probabilities are retained. The nonbacktracking DP overcounts all paths;
upward fixed-point arithmetic and single-edge tail contraction are exact.
"""
from pathlib import Path
from collections import defaultdict,Counter
from fractions import Fraction
import argparse,hashlib,json,time,itertools
import numpy as np
from pair_projection import project_locations,full_circuit,graph,ROOT
S=10**9;A=10**40;DEN=15000;B=Fraction(101,100)
def h(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def ceil(f,s):return (f.numerator*s+f.denominator-1)//f.denominator
def product_no(counts):
    v=Fraction(1)
    for k,n in counts:v*=Fraction(DEN-k,DEN)**n
    return v
def pair_stats(rows,q,edges):
    keys=sorted(q);idx={k:i for i,k in enumerate(keys)}
    ct=[Counter() for _ in edges];overlap=defaultdict(Counter)
    for row in rows:
        a=[(idx[k],v) for k,v in row.items()]
        for i,v in a:ct[i][v]+=1
        for (i,u),(j,v) in itertools.combinations(sorted(a),2):
            # Only adjacent graph edges can occur consecutively in a path.
            if set(edges[i][:2])&set(edges[j][:2]):overlap[i,j][u,v]+=1
    assert all(sum(k*n for k,n in c.items())==edges[i][3] for i,c in enumerate(ct))
    return [tuple(sorted(c.items())) for c in ct],overlap
def run(b,d,K=256,prior=None):
    assert K>=2 and K%2==0
    start=time.perf_counter();c,loc=full_circuit(b,d);q,ids,info,rows=project_locations(c)
    edges,n,z,a,types=graph(q,len(ids))
    prior_path=Path(prior) if prior else None
    if prior_path:
        old=json.loads(prior_path.read_text())
        assert old['graph']==[list(e) for e in edges] and old['selected_detector_ids']==ids and old['boundary0']==z and old['boundary1']==a
        assert old['circuit_sha256']==hashlib.sha256(str(c).encode()).hexdigest()
    ct,overlap=pair_stats(rows,q,edges)
    del rows
    # Exact occupancy probabilities and single moments grouped by local pattern.
    single_cache={};single=[];no=[];powers=[]
    for i,e in enumerate(edges):
        w=e[4];k=(w,ct[i])
        if k not in single_cache:
            q0=product_no(ct[i]);a0=B**w;factor=(1+(a0*a0-1)*(1-q0))/a0
            single_cache[k]=(q0,a0,ceil(factor,S))
        q0,a0,top=single_cache[k];single.append(top);no.append(q0);powers.append(a0)
        assert top<=e[5]
    # Explicit paired factors only when physical locations overlap. The
    # independent-location pairs factor exactly. Cache by local signatures.
    pair_cache={};correction=[]
    for (i,j),v in overlap.items():
        key=(edges[i][4],edges[j][4],ct[i],ct[j],tuple(sorted(v.items())))
        if key not in pair_cache:
            ae,af=no[i],no[j];both_no=ae*af
            for (p,q0),n0 in v.items():
                assert p+q0<=15
                both_no*= (Fraction((DEN-p-q0)*DEN,(DEN-p)*(DEN-q0)))**n0
            joint=1-ae-af+both_no;re=1-ae;rf=1-af
            assert 0<=joint<=re*rf
            be,bf=powers[i],powers[j];x=be*be-1;y=bf*bf-1
            factor=(1+x*re+y*rf+x*y*joint)/(be*bf)
            top=min(ceil(factor,S*S),single[i]*single[j])
            pair_cache[key]=top
        corr=single[i]*single[j]-pair_cache[key]
        if corr:
            # Convert undirected adjacent pair to both chronological arc
            # combinations u->v->w. No invalid reverse edge transitions.
            e0,e1=edges[i],edges[j];common=set(e0[:2])&set(e1[:2]);assert len(common)==1
            v0=next(iter(common))
            in0=2*i+(e0[0]==v0);out1=2*j+(e1[1]==v0)
            in1=2*j+(e1[0]==v0);out0=2*i+(e0[1]==v0)
            correction.append((in0,out1,corr));correction.append((in1,out0,corr))
    u=np.array([v for e in edges for v in e[:2]],np.int64);v=u.reshape(-1,2)[:,::-1].ravel()
    w=np.repeat(np.array(single,dtype=object),2);rev=np.arange(len(u))^1
    ixs=np.array([a0 for a0,b0,c0 in correction],np.int64);jxs=np.array([b0 for a0,b0,c0 in correction],np.int64);delta=np.array([c0 for a0,b0,c0 in correction],dtype=object)
    assert np.all(v[ixs]==u[jxs]) and np.all(ixs!=rev[jxs])
    sums=np.zeros(n,dtype=object);np.add.at(sums,u,w);r=int(max(sums[v]-w[rev]));assert 0<r<S
    # Enumerate oriented directed triangles (first arc i, middle j, last k);
    # every simple witness excludes all of these. Only test starts in positions
    # 1 mod4, so each forbidden contribution is unique in its block.
    adj=[{} for _ in range(n)]
    for i,(a0,b0) in enumerate(zip(u,v)):
        assert int(b0) not in adj[int(a0)];adj[int(a0)][int(b0)]=i
    dc={(int(i),int(j)):int(d) for i,j,d in correction}
    ti=[];tj=[];tk=[];tf=[];tf_last=[];tf_wrap=[]
    for i,(a0,b0) in enumerate(zip(u,v)):
        for c0,j in adj[int(b0)].items():
            if c0==a0 or int(a0) not in adj[c0]:continue
            k=adj[c0][int(a0)]
            ti.append(i);tj.append(j);tk.append(k);tf.append(w[i]*w[j]-dc.get((i,j),0));tf_last.append(w[j]*w[k]-dc.get((j,k),0));tf_wrap.append(w[k]*w[i]-dc.get((k,i),0))
    ti=np.array(ti,np.int64);tj=np.array(tj,np.int64);tk=np.array(tk,np.int64);tf=np.array(tf,dtype=object);tf_last=np.array(tf_last,dtype=object);tf_wrap=np.array(tf_wrap,dtype=object)
    assert np.all(u[ti]==v[tk])
    # Simple four-cycles are disjoint from either triangle's event, hence
    # their contributions may be subtracted without overlap correction.
    qi=[];ql=[];qf=[];qg=[]
    for a0,neighbors in enumerate(adj):
        for b0,i in neighbors.items():
            for c0,j in adj[b0].items():
                if c0==a0:continue
                for d0 in neighbors.keys() & adj[c0].keys():
                    if d0==b0:continue
                    k=adj[c0][d0];l=adj[d0][a0]
                    qi.append(i);ql.append(l)
                    qf.append(w[i]*w[j]-dc.get((i,j),0))
                    qg.append(w[k]*w[l]-dc.get((k,l),0))
    qi=np.array(qi,np.int64);ql=np.array(ql,np.int64)
    qf=np.array(qf,dtype=object);qg=np.array(qg,dtype=object)
    assert np.all(u[qi]==v[ql])
    norm=np.full(len(u),A,dtype=object);norms=[]
    for _ in range(16):
        zz=norm*np.repeat(np.array([e[-1] for e in edges],object),2)
        ss=np.zeros(n,dtype=object);np.add.at(ss,u,zz)
        norm=(ss[v]-zz[rev]+S-1)//S
        norms.append(Fraction(int(max(norm)),A))
    assert 0<norms[-1]<1
    tail_factor=sum(norms)/(1-norms[-1])
    # Odd state = mass of complete pairs plus pending last edge (unweighted).
    # At even transition apply paired factor. At odd apply no factor.
    mass=np.where(np.isin(u,a),np.array(A,dtype=object),0);terminal=np.isin(v,z)
    start_mass=mass.copy();paths=int(sum((mass[terminal]*w[terminal]+S-1)//S))
    for k in range(2,K+1):
        sums=np.zeros(n,dtype=object)
        if k%2==0:
            mw=mass*w;np.add.at(sums,v,mw);numerator=(sums[u]-mw[rev])*w
            np.add.at(numerator,jxs,-mass[ixs]*delta)
            if k%4==0:
                # The triangle in positions 2,3,4 is independently excluded.
                # It intersects the previously removed first-triangle paths
                # only when the first arc equals the fourth. Add back exactly
                # the previously subtracted fixed-point overlap, no estimate.
                overlap_removed=start_mass[tk]*tf_wrap//(S*S)
                second_mass=mass2[ti]-overlap_removed
                assert min(second_mass)>=0
                np.add.at(numerator,tk,-second_mass*tf_last)
                np.add.at(numerator,ql,-(start_mass[qi]*qf//(S*S))*qg)
            assert min(numerator)>=0
            mass=(numerator+S*S-1)//(S*S)
            if k%4==2:mass2=mass.copy()
            paths+=int(sum(mass[terminal]))
        else:
            np.add.at(sums,v,mass);mass=sums[u]-mass[rev];assert min(mass)>=0
            if k%4==3:
                # The prior pair transition rounded upward per destination.
                # Subtract floor of each excluded upper-factor contribution,
                # leaving any rounding slack intact (never subtract a lower
                # probability bound from an unrelated upper bound).
                np.add.at(mass,tk,-(start_mass[ti]*tf//(S*S)))
                assert min(mass)>=0
            else:
                start_mass=mass.copy()
            paths+=int(sum((mass[terminal]*w[terminal]+S-1)//S))
    frontier=int(sum(mass));finite=Fraction(paths,A);tail=Fraction(frontier,A)*tail_factor;upper=min(Fraction(1),finite+tail)
    result={'passed':True,'basis':b,'distance':d,'physical_qubits':len(c.get_final_qubit_coordinates()),'projected_detectors':len(ids),'vertices':n,'edges':len(edges),
            'projection':info,'r1_circuit_sha256':hashlib.sha256(str(c).encode()).hexdigest(),'r2_graph_sha256':h(prior_path) if prior_path else None,
            'exact_single_factor_types':len(single_cache),'exact_overlap_pair_types':len(pair_cache),'adjacent_overlap_pairs':len(overlap),
            'strict_pair_corrections':len(correction),'oriented_triangles':len(ti),'oriented_quadrangles':len(qi),'tail_factor':str(tail_factor),'single_row_norm_upper':str(Fraction(r,S)),'steps':K,
            'finite_upper':str(finite),'tail_upper':str(tail),'per_memory_upper':str(upper),'per_memory_upper_float_display':float(upper),
            'one_basis_10M_union_upper':str(min(Fraction(1),10_000_000*upper)),'target_5e_minus_31_pass':upper<Fraction(5,10**31),
            'scope':'same projected integer-weight MWPM as R2; exact independent categorical occupancy and disjoint paired Markov transfer with all simple block cycle exclusions (triangles and quadrangles, intersection restored exactly); not full correlated decoder or hardware; no endpoint equivalence',
            'wall_seconds':time.perf_counter()-start}
    return result
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--basis',choices=['x','z'],required=True);p.add_argument('--distance',type=int,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--steps',type=int,default=256);p.add_argument('--prior',type=Path)
 a=p.parse_args();r=run(a.basis,a.distance,a.steps,a.prior);a.out.write_text(json.dumps(r,sort_keys=True,indent=2));print(json.dumps(r,sort_keys=True))
