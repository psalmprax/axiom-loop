"""Bounded affine + quadratic idle-span discovery on five actual R4 candidate windows."""
import bisect,gzip,json,hashlib,time
from pathlib import Path
from axiom_loop.ir.window import materialize,digest,commute
from axiom_gtc.omega_qdc_projection import dependencies
from apedp_dyn.omega_qdc_projection import verify_dependencies
from axiom_gtc.omega_adelic_nonlinear import discover
from apedp_dyn.omega_adelic_projection import verify as verify_nonlinear
from axiom_gtc.omega_qdc_virtual import propose
from apedp_dyn.omega_qdc_virtual import verify_virtual


def study(v,forces):
    if v['window']!=forces['window'] or v['witness']!=forces['witness']:raise ValueError('window identity')
    g,coords=materialize(v['selected']['proposal']);oldhash=digest(g)
    if oldhash!=v['selected']['certificate']['candidate_sha256']:raise ValueError('candidate digest')
    lo=v['window'][0];wi=bisect.bisect_left(coords,v['witness']-lo); ranges=v['selected']['ranges']
    # R3 forced_lifetimes are inclusive source events; R4 ranges are half-open.
    raw=forces['mandatory_live']['forced_lifetimes'];clean={}
    if len(raw)!=60 or len({q for q,_,_ in raw})!=60 or any(not a<=v['witness']-lo<=b for q,a,b in raw):raise ValueError('forced lifetime domain')
    for q,a,b in raw:clean.setdefault(bisect.bisect_left(coords,a),[]).append(q)
    def live(points):return {i:[q for q,a,b in raw if a<=coords[i]<=b and not any(q==x and l<=coords[i]<h for x,l,h in ranges)] for i in points}
    aff_points=sorted(set([wi]+list(range(max(0,wi-300),min(len(g),wi+300),20))))
    nl_points=sorted(set([wi]+[i for i in range(max(0,wi-300),min(len(g),wi+301),100)]))
    aff=dependencies(g,clean,aff_points,live(aff_points));non=discover(g,clean,nl_points,live(nl_points));intervals=[];proved=[];rejected=0
    for kind,proposals in [('affine',aff),('quadratic',non)]:
        for i,rs in proposals.items():
            selected={q:cs for q,cs in rs.items() if cs and len(cs)<=24 and not set(cs)&set(rs)} if kind=='affine' else rs
            if not selected:continue
            try:
                proof=(verify_dependencies if kind=='affine' else verify_nonlinear)(g,clean,{i:selected})
            except ValueError:
                rejected+=1;continue
            proved.append({'kind':kind,'event':i,'relations':selected,'proof':proof})
            terms={q:[[x] for x in t] for q,t in selected.items()} if kind=='affine' else selected
            inserts=[g for q,t in terms.items() for g in [[{1:33,2:49}[len(x)],list(x)+[q],None,None] for x in t]]
            end=i
            for k in range(i,len(g)):
                if any(not commute(t,g[k]) for t in inserts) or any(q in g[k][1] for q in selected):break
                end=k+1
            if end>i:
                intervals.append({'kind':kind,'start':i,'end':end,'source_coordinates':[lo+coords[i],lo+coords[end]],'relations':selected,'insertions':inserts,'released':len(selected),'extra_cx':2*sum(x[0]==33 for x in inserts),'extra_ccx':2*sum(x[0]==49 for x in inserts),'spans_peak':i<=wi<end,'proof':proof})
    best=max(intervals,key=lambda r:(r['spans_peak'],(r['end']-r['start'])*r['released'],-r['extra_ccx'],-r['extra_cx']),default=None)
    if best:
        a,b=best['start'],best['end'];p=best['insertions'];best['candidate_hash']=digest(g[:a]+p+g[a:b]+p[::-1]+g[b:])
    peak_virtual=[]
    for rp in proved:
        if rp['event']!=wi or rp['kind']!='affine':continue
        rel=rp['relations'];before=[(33,(c,q),None,None) for q,cs in rel.items() for c in cs];after=[];starts={}
        for q,cs in reversed(list(rel.items())):
            starts.setdefault(wi+len(before)+len(after),[]).append(q)
            after.extend((33,(c,q),None,None) for c in reversed(cs))
        aug=[(o,tuple(qs),b,c) for o,qs,b,c in g[:wi]]+before+after+[(o,tuple(qs),b,c) for o,qs,b,c in g[wi:]];orig=wi+len(before)+len(after)
        endmap={q:bisect.bisect_right(coords,b)+len(before)+len(after)-1 for q,a,b in raw}
        force={}
        for q in rel:force.setdefault(endmap[q],[]).append(q)
        try:
            pr=propose(aug,starts,96,force_close=force);cert=verify_virtual(aug,starts,pr);output=cert.pop('output')
            if any(h>endmap[q] for q,_,h in pr['ranges']):raise ValueError('extra virtual range escapes lifetime')
            count=sum(a<=orig<b for q,a,b in pr['ranges'])
            peak_virtual.append({'status':'EXACT_LOCAL_PEAK_VIRTUAL_RELATION','certificate':cert,'relations':rel,'pointwise_additional_released':count,'pointwise_known_live_after':len(live([wi])[wi])-count,'historical_prefix_live':v['selected']['profile']['at_witness'],'added_gates':len(output)-len(g),'added_ccx':sum(o&127==49 for o,*_ in output)-sum(o&127==49 for o,*_ in g),'force_close':force,'original_boundary':orig})
        except ValueError as ex:peak_virtual.append({'status':'REJECTED','reason':str(ex)})
    return {'witness':v['witness'],'input_hash':oldhash,'clean_premises':clean,'affine_points':aff_points,'quadratic_points':nl_points,'witness_candidate_index':wi,'at_peak_live_known':len(live([wi])[wi]),'affine_peak_proposals':aff.get(wi,{}),'quadratic_peak_proposals':non.get(wi,{}),'proved':proved,'rejected_checkpoint_count':rejected,'intervals':intervals,'best':best,'peak_virtual':peak_virtual,'narrower_whole_decoder_emitted':False}


def run(root):
    vp=root/'qdc-r4-virtual.json.gz';lp=root/'qdc-r3-dqi-schedule.json.gz';v=json.load(gzip.open(vp));l=json.load(gzip.open(lp));assert v['source_sha256']==l['source_sha256'] and v['lifetimes_sha256']==l['lifetimes_sha256'];forced={x['witness']:x for x in l['windows'] if 'mandatory_live' in x};out={'scope':'candidate-window trace relations; R3 clean-start subset, not raw source or global lifetime bounds','source_sha256':v['source_sha256'],'lifetimes_sha256':v['lifetimes_sha256'],'receipt_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (vp,lp)},'rows':[]}
    for x in v['windows']:
        t=time.monotonic();r=study(x,forced[x['witness']]);out['rows'].append(r)
        print(r['witness'],'proved',len(r['proved']),'idle',len(r['intervals']),'peak',r['affine_peak_proposals'],r['quadratic_peak_proposals'],'best',None if not r['best'] else {k:r['best'][k] for k in ('released','spans_peak','start','end','extra_cx','extra_ccx')},'sec',round(time.monotonic()-t,2),flush=True)
        (root/'axiom-ir-r1-five-idle.json').write_text(json.dumps(out,sort_keys=True,separators=(',',':'))+'\n')
    return out

if __name__=='__main__':run(Path(__file__).resolve().parents[2]/'docs/evidence')
