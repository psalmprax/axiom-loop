"""Weighted additive two-chart mask address transport over the actual R13 adaptive gauge.
This is a source candidate; native cell and chart prefix/return verified separately,
Branch selection must prove shifted support excludes zero (old support excludes shift).
No synthetic classical mask transport; source pointers from actual Adaptive geometry.
"""
import kickmix as km
from selected_scan_cell import cell
import inspect,json

def emit_scan_additive(Adaptive,b,D,K,masks,record,selector,shift=1,*,stage=lambda _:None):
    Adaptive._check_record(b,masks,record)
    F,OriginalScan=Adaptive.F,Adaptive.OriginalScan
    spec,adaptive=OriginalScan.fft_geometry(),Adaptive.geometry()
    U=getattr(Adaptive,'direct_finish_source_multiplier',OriginalScan.geometry()['U'])
    M=getattr(Adaptive,'quadratic_finish_public',OriginalScan.Finish.geometry()['M'])
    before=b.num_allocated_qubits
    OriginalScan.emit_basis(b,D);OriginalScan.emit_basis(b,K)
    assert shift!=0;active=covered=0;skips=0;omitted=0
    def source_for(point):
        if point==0:return None,None
        i=spec['log'][point]
        if point in adaptive['fixed_points']:return None,i
        return (record.pivot if i==adaptive['pivot_index']else masks[i]),i
    def load(src,i,divisor,multiplier=1):
        word=b.alloc_bits(12);b.bit_store(word,False)
        if src is None:return word,None
        b.cx(src,word);factor=F.mul(F.mul(adaptive['values'][i],multiplier),F.invert(divisor))
        Adaptive.scale_mask(b,word,factor)
        return word,factor
    def unload(src,word,factor):
        if src is not None:
            Adaptive.scale_mask(b,word,factor,inverse=True);b.cx(src,word)
        b.free(word)
    for coset in spec['cosets']:
        points=[(offset,coset^offset)for offset in range(32)if coset^offset]
        if not points:continue
        OriginalScan.emit_coset_view(b,D,coset);OriginalScan.emit_coset_view(b,K,coset)
        for offset,point in points:
            covered+=1
            old=point^shift
            A0,i=source_for(point);B0,j=source_for(old)
            if old==0:omitted+=1
            if A0 is None and B0 is None:skips+=1;continue
            divisor=F.mul(point,F.mul(OriginalScan.evaluate(U,point),OriginalScan.evaluate(M,point)))
            assert divisor
            A,fa=load(A0,i,divisor);B,fb=load(B0,j,divisor,F.mul(point,F.invert(old)) if old else 1)
            cell(b,D[offset],K[offset],selector,A,B)
            unload(B0,B,fb);unload(A0,A,fa);active+=1
        OriginalScan.emit_coset_view(b,K,coset,inverse=True);OriginalScan.emit_coset_view(b,D,coset,inverse=True)
    OriginalScan.emit_basis(b,K,inverse=True);OriginalScan.emit_basis(b,D,inverse=True)
    assert covered==4095 and b.num_allocated_qubits==before
    assert omitted==1
    record.scans+=1
    return dict(omitted_source_zero=omitted,shift=shift,point_tests=active,physical_positions=covered,skipped_common_fixed=skips,full_cycle=True,static_T=12*active)

def install(V,out,prepare_chart,unprepare_chart,shift=1):
    """Wrap the already-installed R12++ finish map; retain original gauge compensation."""
    closure=inspect.getclosurevars(V.emit).nonlocals
    run=closure['run']
    def complete(b,syndromes,masks,*,j_min=15,scan_positions=4095,stage=lambda _:None):
        V.assert_bindings();assert j_min==15 and scan_positions==4095
        gauge=V.Adaptive.open_gauge(b,list(syndromes),masks,stage=stage)
        selector=prepare_chart(b,syndromes,shift)
        key=V.emit_key_prefix(b,syndromes,j_min=j_min,stage=stage);D,N=key['D'],key['N'];entry=b.num_allocated_qubits
        data=run(b,D,N);assert b.num_allocated_qubits==entry
        scan=emit_scan_additive(V.Adaptive,b,D,N,masks,gauge,selector,shift=shift,stage=stage)
        assert gauge.scans==1 and scan['full_cycle']
        run(b,D,N,True,data);assert b.num_allocated_qubits==entry
        V.emit_key_closing(b,key,stage=stage)
        unprepare_chart(b,syndromes,selector,shift)
        closure=V.Adaptive.close_gauge(b,masks,gauge,stage=stage)
        assert gauge.closed and gauge.scans==1 and closure['all_owned_classical_bits_retired_zero'] and b.num_allocated_qubits==840
        (out/'two_chart_scan.json').write_text(json.dumps(dict(shift=shift,scan=scan,live_qubits=entry),indent=2))
        return dict(source_to_scan='weighted_additive_coherent_mask_transport',scan=scan)
    V.emit=complete
