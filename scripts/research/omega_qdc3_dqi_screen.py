"""R3 DQI actual KMB branchwise dirty lifetime screen at prior peak."""
import argparse,json
from collections import Counter
from pathlib import Path
from omega_qdc_dirty_lifetime import window
from omega_r9_prune_clean import sha
from apedp_dyn.omega_qdc_measurement import check_dirty

def screen(path,life,gate,cap):
    intervals=[(int(q),int(l),int(h),t) for q,l,h,t in map(str.split,life.read_text().splitlines())]
    all_rows=[r for r in intervals if r[1]<=gate<r[2]];rows=[r for r in all_rows if r[3]=='ZERO'];lo=min(r[1] for r in rows);hi=max(r[2] for r in rows)
    ev,depths=window(path,lo,hi);result=[]
    for q,a,b,_ in rows:
        r=check_dirty(ev[a-lo:b-lo],q,depths[a-lo],cap);result.append({'scratch_wire':q,'start':a,'end':b,**r});print(q,r['status'],flush=True)
    return {'source_sha256':sha(path),'lifetimes_sha256':sha(life),'peak':gate,'scratch_live':len(all_rows),'zero_ending_tested':len(rows),'statuses':dict(Counter(r['status'] for r in result)),'proved':sum(r['status'].startswith('EXACT_DIRTY') for r in result),'rows':result,'global_remapping_emitted':False,'candidate_width':None}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('lifetimes',type=Path);p.add_argument('peak',type=int);p.add_argument('out',type=Path);p.add_argument('--cap',type=int,default=96);a=p.parse_args();a.out.write_text(json.dumps(screen(a.source,a.lifetimes,a.peak,a.cap),indent=2)+'\n')
