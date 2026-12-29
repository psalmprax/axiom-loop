"""Re-feed the actual R3 R52 signed-native block and discover a second geometry.
The full rectangular tensor is recovered from literal gate ANF, including dirty
target restoration. Rank-preserving field orbits and weighted frame schedules
are searched; one exact linear-channel placement is then found per e bit.
"""
import argparse,json,random,time,hashlib
from pathlib import Path
from axiom_loop.geometry.rectangular_geometry import literal_bilinear_table,infer_rectangular,expand_tile,fuse_linear_inputs
from axiom_loop.geometry.bilinear_native import adaptive_gate_list,gate_list,tile_shared_left,verify_gate_list,circuit_text
from axiom_loop.geometry.field_geometry import discover_tensor,verify_terms,verify_field,combine,pmul,fpow,inverse_cols,pull_mask,plans,interp_terms,transport_terms
from axiom_r52_block_transfer import kmul,polynomial,direct,peval,inv,kscale,sqrt
from axiom_geo_bilinear_native_validation import native_test
from axiom_geo_chart_schedule import independent_poly

def old_block(offset,pairs,node):
    n=24;m=48;k=144;out=72
    z=(2*node)|(1<<12)
    heads=[(i,[1,2],[3,4])for i in range(offset,offset+pairs)]
    ip=inv(peval(polynomial(heads)[-1],z))
    base=[[kmul(1<<i,1<<j)for j in range(n)]for i in range(n)]
    G=discover_tensor(base);assert G['rank']==99
    normalized=[(a,b,kscale(w,ip))for a,b,w in G['terms']]
    ad,_=adaptive_gate_list(normalized,n,n,n,restarts=3)
    pi,_=gate_list(normalized,n,n,n,optimized=True,restarts=8)
    single=min((ad,pi),key=len)
    shared=tile_shared_left(single,n,n,n,3)
    old=[]
    for side in range(2):
        def ix(q):
            if q<n:return side*n+q
            if q<4*n:
                lane,local=divmod(q-n,n);return m+(2*lane+side)*n+local
            return m+k+q-4*n
        old.extend((op,*(ix(q)for q in qs))for op,*qs in shared)
    return ip,old,single,normalized

def symmetry_terms(terms,c,s,t,power):
    n=c['n'];p=c['modulus'];Li,Ri,Oi=(inverse_cols(c[x])for x in ('left','right','output'))
    L,R,O=(c[x]for x in ('left','right','output'))
    f=lambda x:fpow(x,1<<power,p)
    X=[combine(Li,pmul(f(v),s,p))for v in L]
    Y=[combine(Ri,pmul(f(v),t,p))for v in R]
    div=fpow(pmul(s,t,p),(1<<n)-2,p)
    Z=[combine(O,fpow(pmul(v,div,p),1<<((-power)%n),p))for v in Oi]
    return [(pull_mask(a,X),pull_mask(b,Y),combine(Z,w))for a,b,w in terms]

def count(ops):
    return dict(operations=len(ops),ccx=sum(g[0]==49 for g in ops),cx=sum(g[0]==33 for g in ops),swap=sum(g[0]==34 for g in ops))

def full_native_test(ops,ip,offset,pairs,node,seed,shots,*,binary=None):
    import numpy as np
    import kickmix as km
    n=24;m=48;k=144;out=72;r=random.Random(seed);z=(node*2)|(1<<12)
    st=[];coeff=[];dirty=[];expect=[]
    for _ in range(shots):
        H0=[(i,[r.randrange(4096),r.randrange(4096)],[r.randrange(4096),r.randrange(4096)])for i in range(offset,offset+pairs)]
        P0=polynomial(H0);assert inv(peval(P0[-1],z))==ip
        a,b,e=(r.randrange(1<<n)for _ in range(3));c=[peval(v,z)for v in P0[:6]]
        want=direct(H0,z,a,b,e)
        d=[r.randrange(1<<n)for _ in range(3)]
        st.append(a|(b<<n));coeff.append(sum(v<<(i*n)for i,v in enumerate(c+[e])))
        dirty.append(sum(v<<(i*n)for i,v in enumerate(d)));expect.append(sum((v^w)<<(i*n)for i,(v,w)in enumerate(zip(d,want))))
    def bits(xs,w):return np.array([[(v>>i)&1 for v in xs]for i in range(w)],bool)
    C=km.Circuit.from_file(str(binary),format='kmb')if binary is not None else km.Circuit(circuit_text(ops,m,k+n,out))
    assert len(C)==len(ops)and C.num_qubits==288
    sim=km.Simulator(batch_size=shots,seed=seed+11,counting_operations=True);sim.use_same_registers_as(C)
    def q(a,b):return km.array([km.q(i)for i in range(a,b)])
    for lo,hi,v in [(0,m,st),(m,m+k+n,coeff),(m+k+n,m+k+n+out,dirty)]:sim.write_across_shots(q(lo,hi),bits(v,hi-lo))
    tick=time.monotonic();sim.do(C);elapsed=time.monotonic()-tick
    assert np.array_equal(sim.read_across_shots(q(0,m)),bits(st,m))
    assert np.array_equal(sim.read_across_shots(q(m,m+k+n)),bits(coeff,k+n))
    assert np.array_equal(sim.read_across_shots(q(m+k+n,m+k+n+out)),bits(expect,out))
    assert not np.any(sim.read_phase_flipped_across_shots())
    return dict(shots=shots,operations=len(ops),wires=m+k+n+out,active_t=int(sim.operation_statistics().num_toffoli_like)//shots,value_errors=0,phase_errors=0,restoration_errors=0,simulator_seconds=elapsed)

def run(o):
    n=24;m=48;k=144;out=72;r=random.Random(o.seed)
    ip,old,single,normalized=old_block(o.offset,o.pairs,o.node)
    # This is the first actual input: the literal prior optimized circuit.
    # No field labels or lane grouping enter the recognizer.
    T=literal_bilinear_table(old,m,k,out)
    chart=infer_rectangular(T);assert chart is not None
    tile=chart['tile'];assert chart['width']==24 and len(chart['left'])==2 and len(chart['output'])==3
    assert verify_terms(tile,normalized)
    # Deliberately break a single cross-tile coefficient; must refuse.
    bad=[row[:]for row in T];bad[0][0]^=1
    assert infer_rectangular(bad) is None
    recovered=discover_tensor(tile);assert recovered['rank']==99 and verify_field(tile,recovered['certificate'])
    images=[kscale(1<<i,sqrt(ip))<<(2*n)for i in range(n)]
    def append_e(ops):
        full=[(op,*(q+n if q>=m+k else q for q in qs))for op,*qs in ops]
        for j,v in enumerate(images):
            for h in range(out):
                if v>>h&1:full.append((33,m+k+j,m+k+n+h))
        return full
    old_full=append_e(old)
    first=expand_tile(single,chart)
    assert verify_gate_list(first,T,m,k,out)
    candidates=[];best=(len(old_full),old,old_full,normalized,dict(label='R3'))
    def candidate(label,terms,gates,orbit):
        nonlocal best
        if not verify_terms(tile,terms):raise AssertionError('field orbit')
        rect=expand_tile(gates,chart)
        full,fusion=fuse_linear_inputs(rect,m,k,out,images)
        rec=dict(label=label,orbit=orbit,**count(rect),full_operations=len(full),linear_fusion=fusion['fused_cost'])
        candidates.append(rec)
        if len(full)<best[0]:
            best=(len(full),rect,full,terms,rec)
            print('admitted',label,rec,flush=True)
    candidate('two-axis shared frames',normalized,single,[1,1,0])
    # Pass 2: multiplicities 2 left,6 RHS,3 target. Search schedule and
    # field isotopy orbits with literal full-oracle cost, not single-tile cost.
    cert=recovered['certificate']
    trials=[(1,1,p)for p in range(24)]
    trials += [(r.randrange(1,1<<24),r.randrange(1,1<<24),r.randrange(24))for _ in range(o.orbits)]
    for it,(s,t,f) in enumerate(trials):
        terms=symmetry_terms(recovered['terms'],cert,s,t,f)
        for weights in [(2,6,3),(1,1,1)]:
            gates,_=adaptive_gate_list(terms,n,n,n,restarts=2,seed=o.seed+it,weights=weights)
            candidate(f'orbit-{it}-weights-{weights}',terms,gates,[s,t,f])
    # Equal-rank interpolation charts need not have equal physical costs.
    # Enumerate all minimum-rank plans and vary the rational chart on the
    # GF16 construction. Every candidate reconstructs the *same* literal tile.
    if o.plan_trials:
        p=cert['modulus']
        for bound,d,arr in plans(n):
            if bound!=99 or not d:continue
            ts=transport_terms(cert,interp_terms(p,d,arr))
            for weights in [(2,6,3),(1,1,1)]:
                gates,_=adaptive_gate_list(ts,n,n,n,restarts=3,seed=o.seed+d,weights=weights)
                candidate(f'plan-{d}-weights-{weights}',ts,gates,[1,1,0])
        for i in range(o.plan_trials):
            points=r.sample(list(range(16))+[None],11)
            ts=transport_terms(cert,interp_terms(p,4,((1,11),),rational_points=points))
            for weights in [(2,6,3),(1,1,1)]:
                gates,_=adaptive_gate_list(ts,n,n,n,restarts=2,seed=o.seed+301+i,weights=weights)
                candidate(f'rational-places-{i}-weights-{weights}',ts,gates,points)
    # Pass 3: re-feed the currently retained circuit and search another
    # small neighbourhood of its own certified orbit, not the original.
    assert literal_bilinear_table(best[1],m,k,out)==T
    parent_terms=best[3]
    for it in range(o.refeed):
        s,t,f=r.randrange(1,1<<24),r.randrange(1,1<<24),r.randrange(24)
        terms=symmetry_terms(parent_terms,cert,s,t,f)
        gates,_=adaptive_gate_list(terms,n,n,n,restarts=3,seed=o.seed+791+it,weights=(2,6,3))
        candidate(f'refeed-{it}',terms,gates,[s,t,f])
    # Fourth, use the actual retained rank decomposition for a bounded
    # local frame walk. Every trial is independently costed on the full tile.
    # A random near-best pivot/order is an exploration choice, never a proof.
    local_terms=best[3]
    for i in range(o.walks):
        weights=[(2,6,3),(1,3,2),(1,1,1),(3,7,2),(1,4,1),(2,5,4)][i%6]
        slack=(0,1,2,3)[(i//6)%4]
        pslack=(0,1,2)[(i//24)%3]
        gates,_=adaptive_gate_list(local_terms,n,n,n,restarts=2,seed=o.seed+1201+i,weights=weights,slack=slack,pivot_slack=pslack)
        candidate(f'frame-walk-{i}',local_terms,gates,[1,1,0])
    _,chosen,full,terms,selection=best
    assert verify_gate_list(chosen,T,m,k,out)
    assert not verify_gate_list(chosen+[(17,m+k)],T,m,k,out)
    # Independent packed polynomial evaluator checks every physical input
    # and complete dirty-output signed-permutation value, including e.
    assert independent_poly(old_full,288)==independent_poly(full,288)
    assert independent_poly(old_full,288)!=independent_poly(full+[(17,216)],288)
    native=native_test(chosen,T,m,k,out,o.seed+7,8192)
    a=full_native_test(old_full,ip,o.offset,o.pairs,o.node,o.seed,512)
    b=full_native_test(full,ip,o.offset,o.pairs,o.node,o.seed,512)
    assert a['active_t']==b['active_t']==594
    if o.kmb:
        import kickmix as km
        for label,ops in [('R3',old_full),('REFEED',full)]:
            p=Path(o.kmb)/f'{o.offset}-{o.pairs}-{o.node}-{label}.kmb'
            km.Circuit(circuit_text(ops,m,k+n,out)).to_file(p,format='kmb')
    return dict(seed=o.seed,offset=o.offset,pairs=o.pairs,node=o.node,normalizer=ip,geometry=dict(width=chart['width'],left=chart['left'],right=chart['right'],output=chart['output'],rank=recovered['rank']),baseline=count(old),two_axis=count(first),selected=count(chosen),old_full=a,new_full=b,selected_search=selection,search_candidates=len(candidates),candidates=candidates,negative_geometry_rejected=True,exact_full_polynomial=True,native_bilinear=native,not_complete_decoder=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('output');p.add_argument('--offset',type=int,default=2);p.add_argument('--pairs',type=int,default=4);p.add_argument('--node',type=int,default=7);p.add_argument('--seed',type=int,default=537700);p.add_argument('--orbits',type=int,default=16);p.add_argument('--refeed',type=int,default=12);p.add_argument('--walks',type=int,default=144);p.add_argument('--plan-trials',type=int,default=16);p.add_argument('--kmb');o=p.parse_args()
    d=run(o);Path(o.output).write_text(json.dumps(d,indent=2)+'\n');print({k:v for k,v in d.items()if k not in('geometry','candidates')})
