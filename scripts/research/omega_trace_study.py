"""Reproduce actual-source projected-field discovery and exact gate certification.

The source is supplied by the user; no competition files fetched. A natural
half-register projection is not a proof of whole-decoder substitutability.
"""
import argparse,json,sys,time,collections
from pathlib import Path
from axiom_gtc.omega_trace_projection import projection,rebase,compile_accumulator,scalar_phase,compile_phase
from scientia_x.omega_field_isotopy import discover
from scientia_x.omega_trace_discovery import discover_projection
from apedp_dyn.omega_field_isotopy_certificate import verify
from apedp_dyn.omega_trace_certificate import verify_projection,verify_compiled

def run(root,output):
    sys.path.insert(0,str(root/'r7'))
    from dqi_region_anf import extract
    from affine_bilinear import identify
    rs=json.loads((root/'r7'/'dqi-region-anf.json').read_text())['regions']
    results=[];fail=collections.Counter();t=time.monotonic()
    for start,end,_,gates in extract(root/'r2'/'dqi-optimized.kmb',[(r['start'],r['end']) for r in rs]):
        try:
            z=identify(gates)
            if z is None:continue
            m,old,tail,qs,v=z;T=m['tensor'];n=m['degree'];k=n//2
            c=discover(T);verify(T,c)
        except (OverflowError,ValueError) as e:
            fail[str(e)]+=1;continue
        P,terms=projection(c,k)
        record=verify_projection(T,P,terms)
        # Match natural half-registers before and after the affine tail.
        row_by_q={q:1<<i for i,q in enumerate(m['t'])}
        for op,q in tail:
            if op==33: row_by_q[q[1]]=row_by_q.get(q[1],0)^row_by_q.get(q[0],0)
            elif op==34:row_by_q[q[0]],row_by_q[q[1]]=row_by_q.get(q[1],0),row_by_q.get(q[0],0)
        matches=[]
        candidate_rows=[("normalized_half0",m['t'][:k],[1<<i for i in range(k)]),
                        ("normalized_half1",m['t'][k:],[1<<i for i in range(k,n)])]
        for group in sorted({q//k for q in row_by_q}):
            wires=list(range(group*k,(group+1)*k))
            candidate_rows.append(("post_tail_aligned",wires,[row_by_q.get(q,0) for q in wires]))
        for kind,wires,rows in candidate_rows:
            if not all(rows):continue
            d=discover_projection(c,rows)
            if d is None or d['subfield_degree']!=k:continue
            Q,C=projection(c,k,d['beta']);C=rebase(Q,C,rows)
            proof=verify_projection(T,rows,C)
            compiled=verify_compiled(T,rows,compile_accumulator(n,k,C))
            matches.append({"kind":kind,"wires":wires,"rows":rows,"beta":d["beta"],"proof":proof,"compiled":compiled})
        row,phase_terms=scalar_phase(c)
        ph=verify_compiled(T,[row],compile_phase(n,phase_terms),phase=True)
        results.append({"start":start,"end":end,"degree":n,"source_rank":len(old),"projected":record,"scalar_phase":ph,"natural_matches":matches})
        if len(results)%50==0:print("actual fields",len(results),"natural matches",sum(len(r['natural_matches']) for r in results),flush=True)
    stats={"status":"EXACT_PROJECTED_PRIMITIVES_ONLY","actual_fields":len(results),"by_degree":dict(collections.Counter(r['degree'] for r in results)),
           "basis_pairs_per_projection_pass":sum(r['degree']**2 for r in results),"natural_matches":sum(len(r['natural_matches']) for r in results),
           "blocks_with_natural_matches":sum(bool(r['natural_matches']) for r in results),"failures":dict(fail),"elapsed_s":time.monotonic()-t,
           "whole_decoder_substitution_certified":False,"rows":results}
    output.write_text(json.dumps(stats,separators=(',',':'))+'\n')
    print({k:v for k,v in stats.items() if k!='rows'},flush=True)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument("root",type=Path);a.add_argument("output",type=Path);z=a.parse_args();run(z.root.resolve(),z.output)
