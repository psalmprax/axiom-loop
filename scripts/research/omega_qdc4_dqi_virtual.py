"""Actual KMB symbolic accumulator virtualization. No new complete decoder emitted.
Run against exact R11 KMB + independently scanned lifetime table; source
clean starts are premises proven by that scan, not by the local checker.
"""
import argparse,json
from pathlib import Path
from collections import Counter
from omega_qdc_dirty_lifetime import window
from omega_r9_prune_clean import sha
from axiom_gtc.omega_qdc_virtual import propose
from apedp_dyn.omega_qdc_virtual import verify_virtual

def profile(lifetimes,lo,hi,ranges,peak):
    d=[0]*(hi-lo+1)
    for q,a,b,t in lifetimes:
        a=max(a,lo);b=min(b,hi)
        if a<b:d[a-lo]+=1;d[b-lo]-=1
    for q,a,b in ranges:
        if a<b:d[a]-=1;d[b]+=1
    hist=Counter();s=0;at=None
    for i,x in enumerate(d[:-1]):
        s+=x;hist[s]+=1
        if i+lo==peak:at=s
    return {'peak':max(hist),'at_witness':at,'over49':sum(v for k,v in hist.items() if k>49),'histogram':dict(sorted(hist.items()))}
def study(path,life,witness):
    rows=[(int(q),int(l),int(h),t) for q,l,h,t in map(str.split,life.read_text().splitlines())]
    p=[r for r in rows if r[1]<=witness<r[2]];lo=min(r[1] for r in p);hi=max(r[2] for r in p)
    e,depth=window(path,lo,hi)
    single=[]
    for q,a,b,t in p:
        if depth[a-lo]:continue
        r=propose(e[a-lo:witness-lo+1],{0:[q]},96)
        if any(v==q and l<=witness-a<h for v,l,h in r['ranges']):single.append(q)
    # Try all candidates which survive singly, and alternate choices (all,
    # early and late prefixes). Rank by actual full-window peak not witness.
    options=[]
    for label,selected in [('all',single),('early',sorted(single,key=lambda q:next(a for v,a,_,_ in p if v==q))[:8]),('late',sorted(single,key=lambda q:next(-a for v,a,_,_ in p if v==q))[:8])]:
        starts={}
        for q,a,b,t in p:
            if q in selected:starts.setdefault(a-lo,[]).append(q)
        r=propose(e,starts,96)
        try:
            proof=verify_virtual(e,starts,r,initial_depth=depth[0]);out=proof.pop('output')
        except ValueError as ex:print(witness,label,'REJECTED',ex,flush=True);continue
        # The range must be a prefix of exactly one original certified clean lifetime.
        for q,a,b in r['ranges']:
            if not any(v==q and a+lo==l and b+lo<=h for v,l,h,_ in p):raise ValueError('virtual range leaves lifetime')
        a=profile(rows,lo,hi,r['ranges'],witness)
        counts=Counter(o&127 for o,*_ in out);source=Counter(o&127 for o,*_ in e)
        options.append({'label':label,'starts':starts,'profile':a,'certificate':proof,'ranges':r['ranges'],'instruction_delta':len(out)-len(e),'ccx_delta':counts[49]-source[49],'proposal':r})
        print(witness,label,a,'delta',len(out)-len(e),counts[49]-source[49],flush=True)
    if not options:raise ValueError('no certified local candidate')
    best=min(options,key=lambda r:(r['profile']['peak'],r['profile']['over49'],r['profile']['at_witness'],r['ccx_delta'],r['instruction_delta']))
    return {'witness':witness,'window':[lo,hi],'source':profile(rows,lo,hi,[],witness),'single_survivors':single,'selected':best,'candidates':[{k:v for k,v in c.items() if k!='proposal'} for c in options]}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('lifetimes',type=Path);p.add_argument('out',type=Path);p.add_argument('witness',nargs='+',type=int);a=p.parse_args()
    result={'source_sha256':sha(a.source),'lifetimes_sha256':sha(a.lifetimes),'complete_circuit_emitted':False,'windows':[]}
    for w in a.witness:
        result['windows'].append(study(a.source,a.lifetimes,w));a.out.write_text(json.dumps(result,separators=(',',':'))+'\n')
