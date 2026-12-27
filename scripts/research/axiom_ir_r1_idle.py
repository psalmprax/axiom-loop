"""Prove and extend clean-idle lifetimes on the materialized first R4 candidate.

Uses only the 60 R11 known clean-start premises, then a different APEDP
symbolic evaluator. No raw-circuit or external-lifetime assumptions are added.
"""
import bisect,gzip,json,hashlib
from pathlib import Path
from axiom_loop.ir.window import materialize,digest,commute
from axiom_gtc.omega_qdc_projection import dependencies
from apedp_dyn.omega_qdc_projection import verify_dependencies


def run(root):
    p=root/'qdc-r4-virtual.json.gz';dp=root/'omega-r11-dirty-peak.json'
    old=json.load(gzip.open(p));dirty=json.loads(dp.read_bytes());v=old['windows'][0]
    if dirty['source_sha256']!=old['source_sha256'] or dirty['gate']!=v['witness']: raise ValueError('lineage mismatch')
    gates,coords=materialize(v['selected']['proposal']);oldhash=digest(gates)
    if oldhash!=v['selected']['certificate']['candidate_sha256']: raise ValueError('unbound candidate')
    lo=v['window'][0];wi=bisect.bisect_left(coords,v['witness']-lo)
    rows=[r['scratch'] for r in dirty['rows']];ranges=v['selected']['ranges'];clean={}
    for q,a,b,t in rows:clean.setdefault(bisect.bisect_left(coords,a-lo),[]).append(q)
    points=sorted(set([wi]+list(range(wi-300,wi+300,20))))
    live={i:[q for q,a,b,t in rows if a<=lo+coords[i]<b and not any(q==x and l<=coords[i]<h for x,l,h in ranges)] for i in points}
    all_rel=dependencies(gates,clean,points,live);intervals=[]
    for i,rs in all_rel.items():
        selected={q:cs for q,cs in rs.items() if cs and len(cs)<=24 and not set(cs)&set(rs)}
        if not selected:continue
        try:proof=verify_dependencies(gates,clean,{i:selected})
        except ValueError:continue
        inserts={q:[[33,[c,q],None,None] for c in cs] for q,cs in selected.items()}
        end=i
        for k in range(i,len(gates)):
            if any(not commute(t,gates[k]) for ins in inserts.values() for t in ins) or any(q in gates[k][1] for q in selected):break
            end=k+1
        if end>i:
            intervals.append({'start':i,'end':end,'source_coordinates':[lo+coords[i],lo+coords[end]],'relations':selected,'proof':proof,'insertions':[g for l in inserts.values() for g in l]})
    best=max(intervals,key=lambda r:((r['end']-r['start'])*len(r['relations']),len(r['relations'])))
    a,b=best['start'],best['end'];prefix=best['insertions'];rev=prefix[::-1];rates=[]
    for q in best['relations']:
        if any(q in g[1] for g in gates[a:b]):raise ValueError('idle target touched')
    if any(not commute(g,h) for g in prefix for h in gates[a:b]):raise ValueError('sandwich not commuting')
    candidate=gates[:a]+prefix+gates[a:b]+rev+gates[b:]
    return {'scope':'first hash-bound R4 transformed candidate window, not raw decoder; known clean starts from historical source receipts','input_hash':oldhash,'output_hash':digest(candidate),'input_receipts':{p.name:hashlib.sha256(p.read_bytes()).hexdigest(),dp.name:hashlib.sha256(dp.read_bytes()).hexdigest()},'clean_premises':clean,'checkpoints':points,'witness_candidate_index':wi,'witness_relations':all_rel.get(wi,{}),'certified_idle_intervals':intervals,'selected':best,'extra_cx':len(prefix)+len(rev),'extra_ccx':0,'released_scratch':len(best['relations']),'idle_candidate_events':b-a,'spans_peak':a<=wi<b,'whole_decoder_emitted':False}

if __name__=='__main__':
    root=Path(__file__).resolve().parents[2]/'docs/evidence';r=run(root)
    (root/'axiom-ir-r1-idle.json').write_text(json.dumps(r,sort_keys=True,separators=(',',':'))+'\n')
    print({k:r[k] for k in ('released_scratch','idle_candidate_events','extra_cx','spans_peak')})
