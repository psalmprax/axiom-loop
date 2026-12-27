"""Joint exact multiwire virtualization of source-pinned public 889 prefix windows.

Only clean starts established by the reset-aware scanner are admitted. Source
coordinates are not candidate event coordinates; all virtual states are restored
at every window end. No edited whole binary or global allocator result.
"""
import argparse,hashlib,json
from collections import defaultdict
from pathlib import Path
from omega_qdc_dirty_lifetime import window
from axiom_gtc.omega_qdc_virtual import propose
from apedp_dyn.omega_qdc_virtual import verify_virtual
from axiom_loop.ir.window import digest,overlap_profile
EXPECTED='3c03fa53dd86be8e2ea3caa5d37597d371bc49426605a57a6ae8d31adc3c2ef3'


def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()




def run(source,life,peak_path,n=10,prefix=20000,cap=64):
    r=json.loads(peak_path.read_text())
    if sha(source)!=EXPECTED or sha(life)!=r['lifetime_sha256'] or r['binary_sha256']!=EXPECTED:raise ValueError('source/clean scan mismatch')
    rows=[(int(w),int(a),int(b),t) for w,a,b,t in map(str.split,life.read_text().splitlines())]
    result=[]
    for p,end in r['peak_longest_regions'][:n]:
        z=[(w,a,b,t) for w,a,b,t in rows if a<=p<b and w>=864 and w!=874];lo=min(a for w,a,b,t in z);hi=min(end,lo+prefix)
        if len(z)!=24 or len(set(q for q,a,b,t in z))!=24:raise ValueError('unexpected helper bank')
        events,depth=window(source,lo,hi)
        if depth[0]!=0:raise ValueError('guarded initial boundary')
        starts=defaultdict(list)
        for q,a,b,t in z:starts[a-lo].append(q)
        candidate=propose(events,dict(starts),cap)
        cert=verify_virtual(events,dict(starts),candidate);out=cert.pop('output')
        absolute=[[q,a+lo,b+lo] for q,a,b in candidate['ranges']]
        if any(a<next(s for w,s,e,t in z if w==q) or b>next(e for w,s,e,t in z if w==q) for q,a,b in absolute):raise ValueError('outside source clean-start lifetime')
        profile=overlap_profile(absolute,p,end)
        # Every nonunitary event (phase-carrying HMR included) is preserved
        # verbatim by the independent verifier, with touched dependencies
        # restored. Count it explicitly rather than infer an HMR rewrite.
        original_hmr=[g for g in events if g[0]&127==80]
        emitted_hmr=[g for g in out if g[0]&127==80]
        if original_hmr!=emitted_hmr:raise ValueError('HMR mismatch')
        result.append({'peak_region':[p,end],'screened_source_prefix':[lo,hi],'clean_source_lifetimes':z,'source_digest':digest(events),'absolute_ranges':absolute,'verification':cert,'hmr_events_preserved':len(original_hmr),'added_instructions':len(out)-len(events),'added_ccx':sum(o&127==49 for o,*_ in out)-sum(o&127==49 for o,*_ in events),**profile})
    return {'status':'EXACT_JOINT_LOCAL_ONLY','binary_sha256':EXPECTED,'lifetime_sha256':sha(life),'peak_receipt_sha256':sha(peak_path),'scope':'public third-party 889 binary, not internal decoder; virtual ranges relative to original coordinates, not emitted physical allocation','prefix_events_limit':prefix,'cap':cap,'rows':result,'distinct_peak_coordinates_relieved':sum(x['distinct_peak_coordinates_relieved'] for x in result),'wire_event_coordinates_relieved':sum(x['wire_event_coordinates_relieved'] for x in result),'max_simultaneous_virtual':max(x['max_simultaneous_virtual'] for x in result),'longest_contiguous_relief':max(x['longest_contiguous_relief'] for x in result),'added_instructions':sum(x['added_instructions'] for x in result),'added_ccx':sum(x['added_ccx'] for x in result),'entire_peak_coverage':False,'whole_decoder_emitted':False}

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('source',type=Path);a.add_argument('lifetimes',type=Path);a.add_argument('peak_receipt',type=Path);a.add_argument('output',type=Path);a.add_argument('--prefix',type=int,default=20000);a.add_argument('--count',type=int,default=10);a.add_argument('--cap',type=int,default=64);p=a.parse_args();d=run(p.source,p.lifetimes,p.peak_receipt,p.count,p.prefix,p.cap);p.output.write_text(json.dumps(d,indent=2,sort_keys=True)+'\n');print({k:v for k,v in d.items() if k!='rows'})
