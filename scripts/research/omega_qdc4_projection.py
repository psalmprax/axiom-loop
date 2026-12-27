"""Use verified affine dependencies to insert exact identity sandwiches.
Decompute dependent bits, prove zero starts, then virtualize their recompute
and subsequent gates. No synthetic RANDOM; all candidate opcodes are native.
"""
import argparse,json
from pathlib import Path
from collections import Counter
from omega_qdc_dirty_lifetime import window
from omega_r9_prune_clean import sha
from axiom_gtc.omega_qdc_projection import dependencies
from apedp_dyn.omega_qdc_projection import verify_dependencies
from axiom_gtc.omega_qdc_virtual import propose
from apedp_dyn.omega_qdc_virtual import verify_virtual
from omega_qdc4_dqi_virtual import profile

def run_window(path,life,witness,prefix=True):
    rows=[(int(q),int(l),int(h),t) for q,l,h,t in map(str.split,life.read_text().splitlines())]
    p=[r for r in rows if r[1]<=witness<r[2]];lo=min(r[1] for r in p);hi=max(r[2] for r in p);events,depth=window(path,lo,hi)
    clean={};live={};points=sorted(set([witness-lo]+list(range(max(0,witness-lo-600),min(len(events),witness-lo+5000),100))))
    for q,a,b,t in rows:
        if lo<=a<hi:clean.setdefault(a-lo,[]).append(q)
    for i in points:live[i]=[q for q,a,b,t in rows if a<lo+i<b]
    pp=dependencies(events,clean,points,live,depth[0]);proposals={}
    for i,rs in pp.items():
        # Nonzero relation only, support <32 and no projected controls.
        if rs:proposals[i]={q:cs for q,cs in rs.items() if cs and len(cs)<=24 and not set(cs)&set(rs)}
    # Verify all candidates at once; if the stronger opaque model cannot prove
    # a dependency at a checkpoint, exclude it.
    certified={}
    for i,rs in proposals.items():
        if not rs:continue
        try:verify_dependencies(events,clean,{i:rs},depth[0]);certified[i]=rs
        except ValueError:pass
    if not certified and not prefix:return {'witness':witness,'window':[lo,hi],'status':'NO_CHECKPOINT_DEPENDENCIES'}
    single=[]
    if prefix:
        for q,a,b,t in p:
            if depth[a-lo]:continue
            rr=propose(events[a-lo:witness-lo+1],{0:[q]},96)
            if any(v==q and l<=witness-a<h for v,l,h in rr['ranges']):single.append(q)
    # Exact inverse sandwiches at every independently proved checkpoint.
    augmented=[];starts={};orig=[];insertions=[];force={}
    for i,e in enumerate(events):
        if i in certified:
            rel=certified[i];before=[]
            for q,cs in rel.items():
                before.extend((33,(x,q),None,None) for x in cs)
            begin=len(augmented);augmented+=before
            for q,cs in reversed(list(rel.items())):
                starts.setdefault(len(augmented),[]).append(q)
                augmented.extend((33,(x,q),None,None) for x in reversed(cs))
            insertions.append([i,begin,len(augmented),rel])
        orig.append(len(augmented))
        for q in clean.get(i,()):
            if q in single and any(v==q and a==i+lo for v,a,_,_ in p):starts.setdefault(len(augmented),[]).append(q)
        augmented.append(e)
    # Force materialization before the final source gate of an original lifetime.
    augrows=[]
    for q,a,b,t in rows:
        if a>=hi or b<=lo:continue
        l=0 if a<lo else orig[a-lo];h=len(augmented) if b>hi else orig[b-lo-1]+1
        augrows.append((q,l,h,t));force.setdefault(h-1,[]).append(q)
    # Avoid opening a previously active q in same event as materialization
    # (all projection start events are inserted, not terminal source gates).
    r=propose(augmented,starts,96,force_close=force)
    cert=verify_virtual(augmented,starts,r,initial_depth=depth[0]);out=cert.pop('output')
    for q,a,b in r['ranges']:
        if not any(v==q and l<=a<=b<=h for v,l,h,t in augrows):raise ValueError('virtual range escaped source lifetime')
    prof=profile(augrows,0,len(augmented),r['ranges'],orig[witness-lo]);baseline=profile(rows,lo,hi,[],witness)
    print(witness,'checkpoints',len(certified),'relations',sum(map(len,certified.values())),'peak',prof['peak'],'witness',prof['at_witness'],'over49',prof['over49'],'delta',len(out)-len(events),flush=True)
    return {'witness':witness,'window':[lo,hi],'source':baseline,'projected':prof,'status':'EXACT_LOCAL_PROJECTION_REWRITE','insertions':insertions,'prefix_wires':single,'starts':starts,'dependency_proof':verify_dependencies(events,clean,certified,depth[0]),'relation_certificate':cert,'proposal':r,'source_events':len(events),'candidate_events':len(out),'ccx_delta':sum(o&127==49 for o,*_ in out)-sum(o&127==49 for o,*_ in events),'augmented_source_events':len(augmented)}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('lifetimes',type=Path);p.add_argument('out',type=Path);p.add_argument('witness',nargs='+',type=int);a=p.parse_args()
    res={'source_sha256':sha(a.source),'lifetimes_sha256':sha(a.lifetimes),'complete_circuit_emitted':False,'rows':[]}
    for w in a.witness:
        try:r=run_window(a.source,a.lifetimes,w)
        except ValueError as ex:r={'witness':w,'status':'REJECTED','reason':str(ex)};print(r,flush=True)
        res['rows'].append(r);a.out.write_text(json.dumps(res,separators=(',',':'))+'\n')
