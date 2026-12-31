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
import argparse,hashlib,json,time,itertools,ctypes,subprocess
from array import array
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
def run(b,d,K=256,prior=None,graph_out=None,optimized=False):
    assert K>=2 and K%2==0
    start=time.perf_counter()
    if optimized:
        from schedule import optimized_circuit
        import schedule
        c,loc=optimized_circuit(b,d)
        c.without_noise().detector_error_model()
        optimization_source_sha256=h(schedule.__file__)
    else:
        c,loc=full_circuit(b,d);optimization_source_sha256=None
    ct_key=defaultdict(Counter);overlap_key=defaultdict(Counter)
    def consume(row):
        for k,v in row.items():ct_key[k][v]+=1
        for (i,u),(j,v) in itertools.combinations(sorted(row.items()),2):
            if set(i[0])&set(j[0]):overlap_key[i,j][u,v]+=1
    q,ids,info,rows=project_locations(c,consume)
    assert not rows
    edges,n,z,a,types=graph(q,len(ids))
    prior_path=Path(prior) if prior else None
    if prior_path:
        old=json.loads(prior_path.read_text())
        assert old['graph']==[list(e) for e in edges] and old['selected_detector_ids']==ids and old['boundary0']==z and old['boundary1']==a
        assert old['circuit_sha256']==hashlib.sha256(str(c).encode()).hexdigest()
    shortest={i:0 for i in a};queue=list(a);neighbors=[[] for _ in range(n)]
    for i,j,*_ in edges:neighbors[i].append(j);neighbors[j].append(i)
    for i in queue:
        for j in neighbors[i]:
            if j not in shortest:shortest[j]=shortest[i]+1;queue.append(j)
    shortest_logical=min(shortest[i] for i in z);assert shortest_logical>=d
    assert all(len(neighbors[i])==1 for i in a+z)
    if graph_out:
        new_graph={'basis':b,'distance':d,'graph':[list(e) for e in edges],'selected_detector_ids':ids,'boundary0':z,'boundary1':a,'circuit_sha256':hashlib.sha256(str(c).encode()).hexdigest(),'vertices':n,'edges':len(edges),'projected_detectors':len(ids),'physical_qubits':len(c.get_final_qubit_coordinates()),'edge_q_denominator':DEN,'boundaries':[len(z),len(a)],'shortest_logical_boundary_path':shortest_logical}
        Path(graph_out).write_text(json.dumps(new_graph,separators=(',',':'),sort_keys=True))
    del shortest,queue,neighbors
    keys=sorted(q);idx={k:i for i,k in enumerate(keys)}
    ct=[tuple(sorted(ct_key[k].items())) for k in keys]
    assert all(sum(k*n for k,n in c)==edges[i][3] for i,c in enumerate(ct))
    overlap={(idx[i],idx[j]):v for (i,j),v in overlap_key.items()}
    del ct_key,overlap_key,keys,idx,rows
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
    stats=(len(single_cache),len(pair_cache),len(overlap));del q,overlap,ct,no,powers,single_cache,pair_cache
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
    triangles=array('Q');quads=array('Q')
    for i,(a0,b0) in enumerate(zip(u,v)):
        for c0,j in adj[int(b0)].items():
            if c0==a0 or int(a0) not in adj[c0]:continue
            k=adj[c0][int(a0)]
            triangles.extend((i,j,k,w[i]*w[j]-dc.get((i,j),0),w[j]*w[k]-dc.get((j,k),0),w[k]*w[i]-dc.get((k,i),0)))
    for a0,neighbors in enumerate(adj):
        for b0,i in neighbors.items():
            for c0,j in adj[b0].items():
                if c0==a0:continue
                for d0 in neighbors.keys() & adj[c0].keys():
                    if d0==b0:continue
                    k=adj[c0][d0];l=adj[d0][a0]
                    quads.extend((i,l,w[i]*w[j]-dc.get((i,j),0),w[k]*w[l]-dc.get((k,l),0)))
    tri=np.frombuffer(triangles,dtype=np.uint64).reshape(-1,6)
    quad=np.frombuffer(quads,dtype=np.uint64).reshape(-1,4)
    assert np.all(u[tri[:,0]]==v[tri[:,2]]) and np.all(u[quad[:,0]]==v[quad[:,1]])
    del adj,dc,ixs,jxs,delta
    norm=np.full(len(u),A,dtype=object);norms=[]
    for _ in range(16):
        zz=norm*np.repeat(np.array([e[-1] for e in edges],object),2)
        ss=np.zeros(n,dtype=object);np.add.at(ss,u,zz)
        norm=(ss[v]-zz[rev]+S-1)//S
        norms.append(Fraction(int(max(norm)),A))
    assert 0<norms[-1]<1
    tail_factor=sum(norms)/(1-norms[-1])
    # Native checked 256-bit transfer; byte-identical fixed-point equations.
    source=Path(__file__).with_name('block_transfer.cpp')
    binary=source.with_suffix('.so')
    if not binary.exists() or binary.stat().st_mtime<source.stat().st_mtime:
        subprocess.run(['g++','-O3','-std=c++17','-shared','-fPIC',str(source),'-o',str(binary),'-lgmpxx','-lgmp'],check=True)
    lib=ctypes.CDLL(str(binary));f=lib.transfer
    U=ctypes.c_uint64;P=ctypes.POINTER(U)
    f.argtypes=[U,U,P,P,P,P,P,U,P,U,P,U,U,ctypes.c_void_p,U];f.restype=ctypes.c_int
    uu=np.ascontiguousarray(u,dtype=np.uint64);ww=np.ascontiguousarray(w,dtype=np.uint64)
    aa=np.zeros(n,np.uint64);aa[a]=1;zz=np.zeros(n,np.uint64);zz[z]=1
    co=np.ascontiguousarray(correction,dtype=np.uint64).reshape(-1,3)
    ptr=lambda x:x.ctypes.data_as(P)
    buf=ctypes.create_string_buffer(1024)
    t0=time.perf_counter()
    assert f(n,len(u),ptr(uu),ptr(ww),ptr(aa),ptr(zz),ptr(co),len(co),ptr(tri),len(tri),ptr(quad),len(quad),K,buf,len(buf))==0
    transfer_seconds=time.perf_counter()-t0
    paths,frontier,terminal_dot,terminal_max,tail_steps,quad_groups,quad_sinks=map(int,buf.value.split());finite=Fraction(paths,A);old_tail=Fraction(frontier,A)*tail_factor;terminal_tail=Fraction(terminal_dot,A*A)+Fraction(frontier*terminal_max,A*A)*tail_factor;tail=min(old_tail,terminal_tail);upper=min(Fraction(1),finite+tail)
    result={'passed':True,'basis':b,'distance':d,'physical_qubits':len(c.get_final_qubit_coordinates()),'projected_detectors':len(ids),'vertices':n,'edges':len(edges),
            'projection':info,'r1_circuit_sha256':hashlib.sha256(str(c).encode()).hexdigest(),'r2_graph_sha256':h(prior_path) if prior_path else None,
            'exact_single_factor_types':stats[0],'exact_overlap_pair_types':stats[1],'adjacent_overlap_pairs':stats[2],
            'strict_pair_corrections':len(correction),'oriented_triangles':len(tri),'oriented_quadrangles':len(quad),'native_transfer_seconds':transfer_seconds,'quad_groups':quad_groups,'quad_aggregated_sinks':quad_sinks,'terminal_tail_steps':tail_steps,'old_unfocused_tail_upper':str(old_tail),'terminal_focused_tail_upper':str(terminal_tail),'optimized_native_X_reset_readout':optimized,'extraction_schedule_source_sha256':optimization_source_sha256,'physical_location_census':loc,'shortest_logical_boundary_path':shortest_logical,'campaign_id':json.loads((Path(__file__).parent.parent/'campaign.json').read_text())['problem_id'] if (Path(__file__).parent.parent/'campaign.json').exists() else None,'new_graph_sha256':h(graph_out) if graph_out else None,'native_source_sha256':h(source),'tail_factor':str(tail_factor),'single_row_norm_upper':str(Fraction(r,S)),'steps':K,
            'finite_upper':str(finite),'tail_upper':str(tail),'per_memory_upper':str(upper),'per_memory_upper_float_display':float(upper),
            'one_basis_10M_union_upper':str(min(Fraction(1),10_000_000*upper)),'target_5e_minus_31_pass':upper<Fraction(5,10**31),
            'scope':'same projected integer-weight MWPM as R2; exact independent categorical occupancy and disjoint paired Markov transfer with all simple block cycle exclusions (triangles and quadrangles, intersection restored exactly); not full correlated decoder or hardware; no endpoint equivalence',
            'wall_seconds':time.perf_counter()-start}
    return result
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--basis',choices=['x','z'],required=True);p.add_argument('--distance',type=int,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--steps',type=int,default=256);p.add_argument('--prior',type=Path);p.add_argument('--graph-out',type=Path);p.add_argument('--optimized',action='store_true')
 a=p.parse_args();r=run(a.basis,a.distance,a.steps,a.prior,a.graph_out,a.optimized);a.out.write_text(json.dumps(r,sort_keys=True,indent=2));print(json.dumps(r,sort_keys=True))
