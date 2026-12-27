"""Actual KMB nonlinear projection, local only. Replays proved clean premises."""
import argparse,json
from pathlib import Path
from omega_qdc_dirty_lifetime import window
from omega_r9_prune_clean import sha
from omega_qdc4_dqi_virtual import profile
from axiom_gtc.omega_adelic_nonlinear import discover
from axiom_gtc.omega_qdc_virtual import propose
from apedp_dyn.omega_adelic_projection import verify
from apedp_dyn.omega_qdc_virtual import verify_virtual
def run(path,life,witness):
    rows=[(int(q),int(l),int(h),t) for q,l,h,t in map(str.split,life.read_text().splitlines())]
    p=[r for r in rows if r[1]<=witness<r[2]];lo=min(r[1] for r in p);hi=max(r[2] for r in p)
    events,depth=window(path,lo,hi);clean={}
    for q,a,b,t in rows:
        if lo<=a<hi:clean.setdefault(a-lo,[]).append(q)
    points=sorted(set([witness-lo]+[i for i in range(max(0,witness-lo-1000),min(len(events),witness-lo+2000),250)]))
    live={i:[q for q,a,b,t in rows if a<lo+i<b] for i in points}
    pp=discover(events,clean,points,live,depth[0]);certified={}
    for i,rs in pp.items():
        for q,ts in rs.items():
            try:verify(events,clean,{i:{q:ts}},depth[0]);certified.setdefault(i,{})[q]=ts
            except ValueError:pass
    if not certified:return {'witness':witness,'window':[lo,hi],'proposed':sum(map(len,pp.values())),'status':'NO_CERTIFIED_NONLINEAR_RELATION'}
    aug=[];orig=[];starts={}
    for i,e in enumerate(events):
        if i in certified:
            rel=certified[i]
            for q,ts in rel.items():aug.extend(({1:33,2:49}[len(t)],tuple(t)+(q,),None,None) for t in ts)
            for q,ts in reversed(list(rel.items())):
                starts.setdefault(len(aug),[]).append(q)
                aug.extend(({1:33,2:49}[len(t)],tuple(t)+(q,),None,None) for t in reversed(ts))
        orig.append(len(aug));aug.append(e)
    augrows=[];force={}
    for q,a,b,t in rows:
        if a>=hi or b<=lo:continue
        l=0 if a<lo else orig[a-lo];h=len(aug) if b>hi else orig[b-lo-1]+1
        augrows.append((q,l,h,t));force.setdefault(h-1,[]).append(q)
    pr=propose(aug,starts,96,force_close=force)
    cert=verify_virtual(aug,starts,pr,initial_depth=depth[0]);out=cert.pop('output')
    for q,a,b in pr['ranges']:
        if not any(v==q and l<=a<=b<=h for v,l,h,t in augrows):raise ValueError('range leaves lifetime')
    return {'witness':witness,'window':[lo,hi],'status':'EXACT_LOCAL_NONLINEAR_PROJECTION','proposed':sum(map(len,pp.values())),'relations':sum(map(len,certified.values())),'proposals':certified,'proof':verify(events,clean,certified,depth[0]),'relation_certificate':cert,'proposal':pr,'starts':starts,'source':profile(rows,lo,hi,[],witness),'projected':profile(augrows,0,len(aug),pr['ranges'],orig[witness-lo]),'ccx_delta':sum(o&127==49 for o,*_ in out)-sum(o&127==49 for o,*_ in events),'instruction_delta':len(out)-len(events)}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('lifetimes',type=Path);p.add_argument('out',type=Path);p.add_argument('witness',nargs='+',type=int);a=p.parse_args()
    res={'source_sha256':sha(a.source),'lifetimes_sha256':sha(a.lifetimes),'complete_circuit_emitted':False,'rows':[]}
    for w in a.witness:
        try:r=run(a.source,a.lifetimes,w)
        except ValueError as ex:r={'witness':w,'status':'REJECTED','reason':str(ex)}
        res['rows'].append(r);a.out.write_text(json.dumps(res,separators=(',',':'))+'\n');print({k:v for k,v in r.items() if k in ('witness','status','proposed','relations','ccx_delta','instruction_delta','reason')},flush=True)
