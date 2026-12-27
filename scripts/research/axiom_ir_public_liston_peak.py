"""Read-only lifetime and local rewrite audit on the disclosed public Liston circuit.
No external source execution, changed KMB emission, or official score claim.
"""
import argparse,hashlib,json
from collections import Counter,defaultdict
from pathlib import Path
import numpy as np
from axiom_loop.ir.window import cancel,verify_cancellations,digest
from omega_qdc_dirty_lifetime import window
from omega_r9_prune_clean import parse

EXPECTED='3c03fa53dd86be8e2ea3caa5d37597d371bc49426605a57a6ae8d31adc3c2ef3'


def run(path,life):
    with path.open('rb') as file: h=hashlib.file_digest(file,'sha256').hexdigest()
    if h!=EXPECTED:raise ValueError('external artifact hash mismatch')
    _,counts,_,secs,_=parse(path); ops=np.memmap(path,mode='r',dtype='u1',offset=secs[1][0],shape=(secs[1][1],));L=[(int(q),int(a),int(b),t) for q,a,b,t in map(str.split,life.read_text().splitlines())]
    if any(not 840<=q<889 or not 0<=a<b<=len(ops) for q,a,b,t in L):raise ValueError('lifetime outside artifact')
    events=defaultdict(int);byq=defaultdict(list)
    for q,a,b,t in L:events[a]+=1;events[b]-=1;byq[q].append((a,b,t))
    for q,ls in byq.items():
        ls.sort()
        if any(b>c for (a,b,_),(c,d,_) in zip(ls,ls[1:])):raise ValueError('overlap per wire')
    peak=0;z=0;last=0;regions=[]
    for i,j in sorted(events.items()):
        if z>peak:raise ValueError('sweep inconsistency')
        if z==49 and i>last:
            if regions and regions[-1][1]==last:regions[-1][1]=i
            else:regions.append([last,i])
        z+=j;peak=max(peak,z);last=i
    if z or peak!=49 or not regions:raise ValueError('unexpected scratch peak')
    peak_lives=[];k=0
    for a,b,t in byq[888]:
        while k<len(regions) and regions[k][1]<=a:k+=1
        j=k;count=0
        while j<len(regions) and regions[j][0]<b:
            count+=max(0,min(b,regions[j][1])-max(a,regions[j][0]));j+=1
        if count:peak_lives.append([a,b,t,count])
    if sum(x[3] for x in peak_lives)!=sum(b-a for a,b in regions):raise ValueError('q888 coverage mismatch')
    rows=[]
    for a,b,t,count in peak_lives:
        if t!='ZERO' or b-a>180:continue
        g,depth=window(path,a,b);g=[list(x) for x in g];g=[[o,list(q),bb,c] for o,q,bb,c in g]
        if depth[0]!=0 or any(depth):continue
        try: live,pairs=cancel(g);proof=verify_cancellations(g,pairs,live)
        except ValueError:continue
        if not any(888 in g[i][1] for i in live):rows.append({'source_range':[a,b],'source_digest':digest(g),'proof':proof,'pairs':[[a+i,a+j] for i,j in pairs],'removed_instructions':len(g)-len(live),'removed_ccx':2*sum(g[i][0]==49 for i,j in pairs),'peak_event_coordinates_cleared':count})
    # Bounded initial-prefix virtual screening for the five longest HMR-ending lives.
    from axiom_gtc.omega_qdc_virtual import propose
    from apedp_dyn.omega_qdc_virtual import verify_virtual
    prefixes=[]
    for a,b,t,count in sorted(peak_lives,key=lambda x:x[3],reverse=True)[:5]:
        stop=min(b,a+5000);g,depth=window(path,a,stop)
        if depth[0]:prefixes.append({'source_range':[a,b],'status':'GUARDED_START'});continue
        try:
            pr=propose(g,{0:[888]},96);cert=verify_virtual(g,{0:[888]},pr);out=cert.pop('output')
            vcount=sum(max(0,min(a+end,y)-max(a+start,x)) for q,start,end in pr['ranges'] for x,y in regions if q==888)
            prefixes.append({'source_range':[a,b],'screened_prefix':[a,stop],'historical_peak_count':count,'peak_event_coordinates_virtualized':vcount,'added_ccx':sum(o&127==49 for o,*_ in out)-sum(o&127==49 for o,*_ in g),'certificate':cert})
        except ValueError as ex:prefixes.append({'source_range':[a,b],'status':'REJECTED','reason':str(ex)})
    closure_types=Counter((t,str(int(ops[b-1])&127)) for q,a,b,t in L if t!='END')
    first=regions[0][0];active=[r for r in L if r[1]<=first<r[2]]
    return {'scope':'public 889-wire external artifact basis-value scan and bounded local transformations; no phase/score or full circuit claim','binary_sha256':h,'lifetime_sha256':hashlib.sha256(life.read_bytes()).hexdigest(),'peak_scratch':peak,'peak_witness':first,'peak_regions':regions,'peak_total_coordinates':sum(b-a for a,b in regions),'peak_longest_regions':sorted(regions,key=lambda r:r[1]-r[0],reverse=True)[:10],'first_active':active,'closure_opcodes':[[t,op,c] for (t,op),c in sorted(closure_types.items())],'q888_peak_lifetimes':len(peak_lives),'q888_peak_lifetime_types':dict(Counter(x[2] for x in peak_lives)),'q888_peak_coverage_by_type':{t:sum(x[3] for x in peak_lives if x[2]==t) for t in {x[2] for x in peak_lives}},'exact_cancellations':rows,'exact_cancellation_peak_coordinates':sum(r['peak_event_coordinates_cleared'] for r in rows),'long_prefix_virtual_screens':prefixes,'whole_decoder_emitted':False}

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('source',type=Path);a.add_argument('lifetimes',type=Path);a.add_argument('output',type=Path);p=a.parse_args();r=run(p.source,p.lifetimes);p.output.write_text(json.dumps(r,sort_keys=True,separators=(',',':'))+'\n');print({k:r[k] for k in ('peak_witness','peak_total_coordinates','exact_cancellation_peak_coordinates','q888_peak_lifetime_types')})
