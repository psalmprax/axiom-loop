"""Experimental U* amplitude key for actual R13 generator, regular high-weight charts.
Reuse original 33-head extractor, add q17 single query, one infinity tail,
34-head reversible synthesis, original finish map and full-field amplitude scan.
Earlier singular pivots are not repaired; no promotion without native stress.
"""
from pathlib import Path
import inspect,json,kickmix as km
import confluent_ext as CE
import endnode as EN
F=CE.F
NODES=tuple([0]+[a for a in range(1,17)for _ in range(2)]+[17])

def geometry_factory(rows_from_columns):
    cache={}
    def geometry():
        if cache:return cache['spec']
        U=[1]
        for a in NODES:
            k=CE._kappa(a);o=[0]*(len(U)+2)
            for i,c in enumerate(U):o[i]^=F.mul(c,k);o[i+1]^=c;o[i+2]^=c
            U=o
        assert len(U)==69 and U[0] and U[-1]==1
        V,Dv={},{}
        for a in range(18):
            al=CE._alpha(a);pw=[1]
            for _ in range(70):pw.append(CE._kmul(pw[-1],al))
            for r in range(1,71):
                v=d=0
                for j in range(max(0,len(U)-r)):
                    v^=CE._kmul(U[j+r],pw[j])
                    if j%2:d^=CE._kmul(U[j+r],pw[j-1])
                V[a,r]=v;Dv[a,r]=d
        cols=[]
        for k in range(70):
            r=k+1
            for i in range(12):
                c=1<<i;o=0
                for s,a in enumerate(NODES):
                    if s==0 or s==33 or s%2==1:val=CE._kmul(c,V[a,r])
                    else:
                        rk=CE._sqrt(CE._kappa(0)^CE._kappa(a));val=CE._kmul(rk,CE._kmul(CE._sqrt(c),CE._ksqrt(Dv[a,r])))^CE._ksqrt(CE._kmul(c,V[a,r]))
                    o|=val<<(24*s)
                ux=lambda i:U[i] if 0<=i<len(U)else 0
                o|=F.mul(c,ux(r-1))<<816
                # Pass at infinity sees 34 q*=1+t+ct², so pi0=1 and sg0=0.
                o|=CE._sqrt(F.mul(c,ux(r-2)))<<828
                cols.append(o)
        inv=CE._gf2_inverse_columns(cols,840);cache['spec']=dict(U=tuple(U),field_matrix=None,forward_rows=rows_from_columns(cols),inverse_rows=rows_from_columns(inv),confluent=True,slot_node=NODES);return cache['spec']
    return geometry

def configure_geometry():
    CE.confluent_geometry_factory=geometry_factory
    CE.SLOT_NODE=NODES

def single17_forward(ext,b,heads,carry,W):
    # W=own value of G at alpha17; original carry is common unit.
    A,O=ext.A,ext.Original;rec=A.emit_prefix(b,carry,W)
    for i,head in enumerate(heads[:33]):ext.plain_query(head,W,carry,NODES[i],17,False)
    # On a regular prefix W=N value nonzero. Store quotient h=d/n and unit n.
    f=b.alloc_qubits(1)[0];ext.zero(W,f);b.cswap(f,W,carry)
    div=O.divide_deferred(b,W,carry);b.swap(W,carry);ext.RQ.node_view(b,W,17)
    return rec,div,f

def single17_reverse(ext,b,heads,carry,W,rec):
    scale,div,f=rec;A,O=ext.A,ext.Original;ext.RQ.node_view(b,W,17);b.swap(W,carry);O.restore_with_shared_norm(b,W,carry,div);b.cswap(f,W,carry);ext.Tail.erase_zero_flag(b,W,f);b.free(km.array([f]))
    for i in reversed(range(33)):ext.plain_query(heads[i],W,carry,NODES[i],17,True)
    A.emit_closing(b,carry,W,scale)

class InfinitySeed:
    def __init__(self,Tail,shift):self.Tail=Tail;self.pass_=EN.Pass(NODES,False);self.shift=shift
    def flag(self,b,n):
        f=b.alloc_qubits(1)[0];self.Tail.zero_xor(b,n,f);return f
    def erase(self,b,n,f):self.Tail.erase_zero_flag(b,n,f);b.free(km.array([f]))
    def add_dummy(self,b,f,d,e):
        # Conditional multiply by public shift into lower denominator coefficient.
        if self.shift==1:
            for i in range(12):b.ccx(f,d[i],e[i])
        else:
            R=EN.const_rows(self.shift);Ri=EN.const_rows(F.invert(self.shift));EN.lin(b,d,R)
            for i in range(12):b.ccx(f,d[i],e[i])
            EN.lin(b,d,Ri)
    def forward(self,b,heads,f1,f2,lam):
        start=EN.scale_words(b,[f1,f2],lam);n,d,e=self.pass_.forward(b,heads,f1,lam,f2)
        zero=self.flag(b,n);b.cx(zero,n[0]);debt=EN.deferred_scale(b,d,n);b.cx(zero,n[0])
        EN.lin(b,e,EN.R_SQ);self.add_dummy(b,zero,d,e);EN.lin(b,n,EN.R_SQ);self.erase(b,n,zero)
        return [n],[e,d],dict(start=start,debt=debt,terminal=(n,d,e))
    def reverse(self,b,heads,N,D,record):
        n=N[0];e,d=D;assert all(tuple(x)==tuple(y)for x,y in zip((n,d,e),record['terminal']))
        zero=self.flag(b,n);EN.lin(b,n,EN.R_SQRT);self.add_dummy(b,zero,d,e);EN.lin(b,e,EN.R_SQRT);b.cx(zero,n[0]);EN.unscale_words(b,[d],n,[record['debt']]);b.cx(zero,n[0]);self.erase(b,n,zero)
        f1,lam,f2=self.pass_.reverse(b,heads,n,d,e);EN.unscale_words(b,[f1,f2],lam,record['start']);return f1,lam,f2

def install_key(V,inst,shift):
    ext=inst['ext'];Public=inst['Public'];Tail=V.P.Tail;Syn=V.P.Synthesis;seed=InfinitySeed(Tail,shift);import fused_crt_synthesis as ActualSyn;guard=CE.Guard3(ActualSyn,Tail,V.P.Arithmetic)
    def prefix(b,syndromes,*,j_min=15,stage=lambda _:None):
        assert len(syndromes)==70;Public.emit(b,syndromes)
        heads=[km.array([*syndromes[2*i],*syndromes[2*i+1]])for i in range(34)]
        carry=b.alloc_qubits(24);b.x(carry[0]);rec=ext.prefix(b,heads[:33],carry,stage=stage);oldE=rec.pop('E')
        extra=single17_forward(ext,b,heads,carry,heads[33]);stage('ustar_q17_single')
        gauge=Tail.gauge_prefix(b,carry);N,D,endrecord=seed.forward(b,heads,syndromes[68],syndromes[69],carry[:12]);out=(list(N),list(D));synth=[];stage('ustar_infinity_seed')
        for i in range(33,-1,-1):
            Pw=[heads[i][:12],heads[i][12:]];r=Syn.emit_prefix(b,N,D,Pw,i,guarded=False);synth.append((N,D,Pw,r));N,D=D,N+Pw
        assert len(N)==35 and len(D)==36
        return dict(N=N,D=D,heads=heads,carry=carry,record=rec,oldE=oldE,extra=extra,gauge=gauge,end=endrecord,end_out=out,synth=synth,syndromes=syndromes)
    def closing(b,key,*,stage=lambda _:None):
        for N,D,Pw,r in reversed(key['synth']):
            if r.node_index%2==1 and r.node_index<33:guard.closing(b,N,D,Pw,r)
            else:Syn.emit_closing(b,N,D,Pw,r)
        heads,carry=key['heads'],key['carry'];N,D=key['end_out'];f1,lam,f2=seed.reverse(b,heads,N,D,key['end']);assert tuple(lam)==tuple(carry[:12]);assert tuple(f1)==tuple(key['syndromes'][68]) and tuple(f2)==tuple(key['syndromes'][69])
        Tail.gauge_return(b,carry,key['gauge']);single17_reverse(ext,b,heads,carry,heads[33],key['extra'])
        # Regular high-weight chart has original first-slot flags all zero.
        # This is not a full arbitrary low-weight / singular pivot replacement.
        E=key['oldE'];rec=key['record'];rec['E']=E;rec['mz']=None
        ext.closing(b,heads[:33],carry,rec,stage=stage);b.x(carry[0]);b.free(carry);Public.emit(b,key['syndromes'],True)
    V.emit_key_prefix=prefix;V.emit_key_closing=closing

def shift_moments(b,S,shift):
    assert shift==1
    for bit in (1,2,4,8,16,32,64):
        for j in range(70):
            if j&bit:b.cx(S[j^bit],S[j])

def install_complete(V,out,shift=1):
    from amplitude_scan_adapter import emit_scan_amplitude
    run=inspect.getclosurevars(V.emit).nonlocals['run'];M=V.Adaptive.quadratic_finish_public
    def emit(b,S,masks,*,j_min=15,scan_positions=4095,stage=lambda _:None):
        gauge=V.Adaptive.open_gauge(b,list(S),masks,stage=stage);shift_moments(b,S,shift);k=V.emit_key_prefix(b,S,j_min=j_min,stage=stage);D,N=k['D'],k['N'];entry=b.num_allocated_qubits
        data=run(b,D,N);assert b.num_allocated_qubits==entry
        scan=emit_scan_amplitude(V.Adaptive,b,D,N,masks,gauge,selector=None,shift=shift,finish_multiplier=M,stage=stage);assert gauge.scans==1 and scan['full_cycle']
        run(b,D,N,True,data);assert b.num_allocated_qubits==entry;V.emit_key_closing(b,k,stage=stage);shift_moments(b,S,shift);close=V.Adaptive.close_gauge(b,masks,gauge,stage=stage);assert gauge.closed and gauge.scans==1 and close['all_owned_classical_bits_retired_zero'] and b.num_allocated_qubits==840
        (out/'amplitude-scan.json').write_text(json.dumps({'shift':shift,'scan':scan,'live_before_scan':entry,'scope':'experimental regular high-weight U* extraction'},indent=2));return {'scan':scan}
    V.emit=emit
