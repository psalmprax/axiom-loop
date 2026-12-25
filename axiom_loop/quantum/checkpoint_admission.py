"""Fail-closed admission and resource accounting for checkpoint research.

A local narrow segment is not a full-circuit width certificate. Only audited
zero-extra-Toffoli windows are admitted to a local compression plan. No
competition promotion is inferred from this plan.
"""
from __future__ import annotations

def select_local_checkpoints(static_records,dynamic_records,source_windows,reference_width=900):
    """Select best independently certified zero-extra-Toffoli window per ID."""
    groups={int(g['index']):g for g in source_windows}
    picked={}
    for kind,records in [('static',static_records),('dynamic',dynamic_records)]:
        for r in records:
            idx=int(r['index'])
            if idx not in groups:raise ValueError(f'unknown source window {idx}')
            if kind=='static':
                good=(r.get('roundtrip_ccx')==0 and r.get('phase_and_classical_exact') is True
                      and r.get('symbolic_encoder_and_restore_exact') is True
                      and r.get('independent_remap_exact') is True
                      and r.get('binary_exact_remap') is True)
            else:
                good=(r.get('extra_toffoli')==0 and r.get('phase_restoration_classical_match') is True
                      and r.get('exact_source_gate_match') is True
                      and r.get('independent_repository_proof') is True
                      and r.get('binary_roundtrip_exact') is True)
            if not good:continue
            w=int(r['width']);g=groups[idx]
            if not 0<w<reference_width:continue
            x={'index':idx,'kind':kind,'width':w,'start':g['start'],'end':g['end'],
               'peak_steps':g['peak_steps'],'additional_toffoli':0}
            if idx not in picked or w<picked[idx]['width']:picked[idx]=x
    chosen=sorted(picked.values(),key=lambda x:x['start'])
    if any(a['end']>b['start'] for a,b in zip(chosen,chosen[1:])):
        raise ValueError('overlapping windows require independent integration certification')
    total=sum(g['peak_steps'] for g in source_windows)
    covered=sum(r['peak_steps'] for r in chosen)
    return {'status':'LOCAL_CHECKPOINT_PLAN_ONLY','accepted_windows':len(chosen),
            'minimum_local_width':min((r['width'] for r in chosen),default=reference_width),
            'covered_peak_steps':covered,'source_peak_steps':total,
            'remaining_peak_steps':total-covered,'peak_coverage_fraction':covered/total if total else 0,
            'complete_circuit_verified':False,'full_decoder_width':reference_width,
            'competition_promotion':False,'windows':chosen}
