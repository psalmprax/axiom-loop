"""Transfer the R2 geometry engine to the actual R52 field arithmetic.
A block application is tested as a dirty-output XOR oracle; coefficients are
inputs, not free prepared state. Does not claim an in-place decoder or packing.
"""
import json,argparse,random,time
from pathlib import Path
from axiom_r52_block_transfer import mul,kmul,polynomial,direct,apply,peval,inv,kscale,sqrt
from axiom_loop.geometry.field_geometry import discover_tensor,verify_field,verify_terms,combine
from axiom_loop.geometry.bilinear_native import gate_list,adaptive_gate_list,verify_gate_list,circuit_text,tile_shared_left
from axiom_geo_bilinear_native_validation import native_test

def run(seed, cases, offset=2, pairs=4, node=7):
    if not 1<=offset<offset+pairs<=node<=16:raise ValueError("distinct ordered nodes")
    r=random.Random(seed)
    fields=[]
    for n,fn in [(12,mul),(24,kmul)]:
        table=[[fn(1<<i,1<<j)for j in range(n)]for i in range(n)]
        g=discover_tensor(table)
        assert g['recognized'] and verify_field(table,g['certificate']) and verify_terms(table,g['terms'])
        old,b=gate_list(g['terms'],n,n,n,optimized=False)
        fixed,f=gate_list(g['terms'],n,n,n,optimized=True,restarts=8)
        adaptive,a=adaptive_gate_list(g['terms'],n,n,n,restarts=3)
        ops,chosen=min([(fixed,f),(adaptive,a)],key=lambda x:x[1]['operations'])
        assert verify_gate_list(ops,table,n,n,n)
        shots=1<<(max(8,(n*n-1).bit_length()))
        native=native_test(ops,table,n,n,n,seed+n,shots)
        fields.append(dict(n=n,rank=g['rank'],baseline=b,fixed=f,adaptive=a,selected=chosen,simulator=native))
    n=24;m=48;k=144;out=72
    # R52 apply() has three dot products of length two over K. At a public
    # node P is a fixed nonzero F coefficient. Absorb 1/P in output chart.
    z=(2*node)|(1<<12);H=[(i,[r.randrange(4096),r.randrange(4096)],[r.randrange(4096),r.randrange(4096)])for i in range(offset,offset+pairs)]
    P=polynomial(H);ip=inv(peval(P[-1],z))
    base=[[kmul(1<<i,1<<j)for j in range(n)]for i in range(n)]
    G=discover_tensor(base);assert G['rank']==99
    terms=[];separate=[];separate_fresh=[];table=[[0]*k for _ in range(m)]
    for j in range(6):
        lhs=(j%2)*n;rhs=j*n;dst=(j//2)*n
        t=[(a,b,kscale(w,ip))for a,b,w in G['terms']]
        g,_=adaptive_gate_list(t,n,n,n,restarts=2)
        f,_=gate_list(t,n,n,n,optimized=True,restarts=4)
        naive,_=gate_list(t,n,n,n,optimized=False)
        def shift(g):
            def ix(q):return q+lhs if q<n else m+rhs+q-n if q<2*n else m+k+dst+q-2*n
            return [(o,*(ix(q)for q in args))for o,*args in g]
        separate+=shift(min((g,f),key=len));separate_fresh+=shift(naive)
        terms.extend((a<<lhs,b<<rhs,w<<dst)for a,b,w in t)
        for i in range(n):
            for h in range(n):table[i+lhs][h+rhs]=kscale(base[i][h],ip)<<dst
    joint,jm=gate_list(terms,m,k,out,optimized=True,restarts=3)
    # Tile the exact same recovered multiplicative chart over three outputs.
    # Common left-coordinate changes act ONCE, independent right and target
    # changes act on all three lanes, and each product keeps its own target.
    # No extra ancilla; source/target charts are restored by construction.
    normalized=[(a,b,kscale(w,ip))for a,b,w in G['terms']]
    ad,_=adaptive_gate_list(normalized,n,n,n,restarts=3)
    pi,_=gate_list(normalized,n,n,n,optimized=True,restarts=8)
    tiled=[]
    shared=tile_shared_left(min((ad,pi),key=len),n,n,n,3)
    for side in range(2):
        def ix(q):
            if q<n:return side*n+q
            if q<4*n:
                lane,local=divmod(q-n,n);return m+(2*lane+side)*n+local
            return m+k+q-4*n
        tiled.extend((op,*(ix(q)for q in qs))for op,*qs in shared)
    chosen=min((joint,separate,tiled),key=len)
    for gates in (separate_fresh,separate,joint,tiled):
        assert verify_gate_list(gates,table,m,k,out)
    # Verify an intentionally corrupted output target is rejected.
    assert not verify_gate_list(chosen+[(17,m+k)],table,m,k,out)
    ns=1<<((m*k-1).bit_length())
    native=native_test(chosen,table,m,k,out,seed+7,ns)
    # Include the remaining LINEAR e/sqrt(P) channel. Test the literal
    # native full block application against the independent old half-steps,
    # using different head assignments with the same public nodes.
    import numpy as np
    import kickmix as km
    full=[(op,*(q+n if q>=m+k else q for q in qs))for op,*qs in chosen]
    for i in range(n):
        image=kscale(1<<i,sqrt(ip))
        for j in range(n):
            if image>>j&1:full.append((33,m+k+i,m+k+n+2*n+j))
    shots=512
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
    C=km.Circuit(circuit_text(full,m,k+n,out));sim=km.Simulator(batch_size=shots,seed=seed+11,counting_operations=True);sim.use_same_registers_as(C)
    def q(a,b):return km.array([km.q(i)for i in range(a,b)])
    for lo,hi,v in [(0,m,st),(m,m+k+n,coeff),(m+k+n,m+k+n+out,dirty)]:sim.write_across_shots(q(lo,hi),bits(v,hi-lo))
    sim.do(C)
    assert np.array_equal(sim.read_across_shots(q(0,m)),bits(st,m))
    assert np.array_equal(sim.read_across_shots(q(m,m+k+n)),bits(coeff,k+n))
    assert np.array_equal(sim.read_across_shots(q(m+k+n,m+k+n+out)),bits(expect,out))
    assert not np.any(sim.read_phase_flipped_across_shots())
    full_native=dict(shots=shots,operations=len(full),wires=m+k+n+out,active_t=int(sim.operation_statistics().num_toffoli_like)//shots,value_errors=0,phase_errors=0,restoration_errors=0)
    checks=0;bad=0
    for _ in range(cases):
        H=[(i,[r.randrange(4096),r.randrange(4096)],[r.randrange(4096),r.randrange(4096)])for i in range(offset,offset+pairs)]
        P=polynomial(H)
        for target in range(offset+pairs,17):
            z0=(target*2)|(1<<12);a,b,e=(r.randrange(1<<24)for _ in range(3))
            assert direct(H,z0,a,b,e)==apply(P,z0,a,b,e)
            Q=[x[:] for x in P];Q[4][0]^=1
            bad+=apply(Q,z0,a,b,e)!=direct(H,z0,a,b,e);checks+=1
    return dict(seed=seed,offset=offset,pairs=pairs,node=node,fields=fields,block=dict(coefficient_inputs=144,state_inputs=48,dirty_outputs=72,total_oracle_wires=264,ccx=594,naive_operations=len(separate_fresh),separate_geometry_operations=len(separate),joint_geometry_operations=len(joint),tiled_geometry_operations=len(tiled),selected_operations=len(chosen),reference_checks=checks,mutation_rejections=bad,native=native,full_native=full_native,normalizer=ip,not_complete_decoder=True))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('output');p.add_argument('--seed',type=int,default=535252);p.add_argument('--cases',type=int,default=64);p.add_argument('--offset',type=int,default=2);p.add_argument('--pairs',type=int,default=4);p.add_argument('--node',type=int,default=7);a=p.parse_args()
    res=run(a.seed,a.cases,a.offset,a.pairs,a.node);Path(a.output).write_text(json.dumps(res,indent=2)+'\n');print(json.dumps(res,indent=2))
