"""Replay candidate-window artifact hashes and exact local cancellation proofs."""
import gzip,json,hashlib
from pathlib import Path
from axiom_loop.ir.window import materialize,digest,cancel,verify_cancellations


def run(root):
    p=root/'qdc-r4-virtual.json.gz';raw=json.load(gzip.open(p)); dirty_path=root/'omega-r11-dirty-peak.json'; dirty=json.loads(dirty_path.read_bytes()); rows=[]
    if dirty['source_sha256']!=raw['source_sha256']: raise ValueError('source lineage mismatch')
    for w in raw['windows']:
        s=w['selected'];events,coords=materialize(s['proposal']); oldhash=digest(events)
        if oldhash!=s['certificate']['candidate_sha256'] or len(events)!=s['certificate']['candidate_events']: raise ValueError('candidate trace not hash bound')
        live,pairs=cancel(events); proof=verify_cancellations(events,pairs,live)
        removed_ccx=2*sum(events[i][0]==49 for i,j in pairs)
        row={'witness':w['witness'],'input_hash':oldhash,'output_hash':digest([events[i] for i in live]),'proof':proof,'pairs':pairs,'input_events':len(events),'output_events':len(live),'removed_ccx':removed_ccx,'original_candidate_delta':s['instruction_delta'],'new_delta':s['instruction_delta']-len(events)+len(live),'original_ccx_delta':s['ccx_delta'],'new_ccx_delta':s['ccx_delta']-removed_ccx,'historical_witness_scratch':s['profile']['at_witness'],'actual_window_reallocated':False}
        if w['witness']==dirty['gate']:
            lo=w['window'][0]; removed=set(i for pair in pairs for i in pair);delays=[];zero_rows=[]
            for d in dirty['rows']:
                q,a,b,t=d['scratch']; uses=[i for i,(g,c) in enumerate(zip(events,coords)) if a<=lo+c<b and q in g[1]]; after=[i for i in uses if i not in removed]
                if after and uses and coords[after[0]]>coords[uses[0]]: delays.append([q,lo+coords[uses[0]],lo+coords[after[0]]])
                if t=='ZERO':
                    # Confirm endpoint against the actual candidate, not an abstract matching.
                    last=events[uses[-1]];zero_rows.append({'scratch':d['scratch'],'final_gate':last,'final_source_event':lo+coords[uses[-1]],'guarded_phase_count':sum(events[i][0] in (144,160,176) for i in uses)})
            row['peak_lifetime_first_touch_delays']=delays;row['zero_lifetimes']=zero_rows
        rows.append(row)
    return {'scope':'hash-bound prior R4 candidate windows; not original raw KMB or fresh full-width allocation','r11_source_sha256':raw['source_sha256'],'input_receipt_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'dirty_receipt_sha256':hashlib.sha256(dirty_path.read_bytes()).hexdigest(),'rows':rows,'total_removed':sum(r['input_events']-r['output_events'] for r in rows),'total_removed_ccx':sum(r['removed_ccx'] for r in rows),'whole_decoder_emitted':False}

if __name__=='__main__':
    root=Path(__file__).resolve().parents[2]/'docs/evidence';out=run(root)
    (root/'axiom-ir-r1-windows.json').write_text(json.dumps(out,sort_keys=True,separators=(',',':'))+'\n')
    print(out['total_removed'],out['total_removed_ccx'])
