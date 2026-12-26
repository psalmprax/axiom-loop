"""Conservative source consumer screen for dirty-accumulator phase movement.

For a coordinate whose bilinear delta is transported by a permutation-only
tail, a first-touch unguarded HMR permits commuting its XOR into an
outcome-controlled phase, even on an entangled dirty target. Require every
input wire to remain unchanged until that HMR. This screen does not compile
a replacement or claim width savings.
"""
import argparse,json,struct
from pathlib import Path
import numpy as np

def screen(source,models,horizon=4096):
    from omega_r9_prune_clean import parse,sha
    _,counts,_,sec,_=parse(Path(source))
    c={k:np.memmap(source,mode='r',dtype='u1' if k==1 else '<u4',offset=sec[k][0],shape=(sec[k][1]//(1 if k==1 else 4),)) for k in range(1,8)}
    op=c[1];old=depth=0;ordinals=[0]*4;regions=[];matches=[]
    for r in sorted(models,key=lambda r:r['end']):
        end=r['end'];m=r['model'];tail=r['tail']
        for pos in range(old,end,1<<22):
            a=op[pos:min(pos+(1<<22),end)]
            depth+=int(np.count_nonzero(a==129))-int(np.count_nonzero(a==1))
            for k in (1,2,3):ordinals[k]+=int(np.count_nonzero((a&48)==k*16))
        old=end
        if depth!=0 or any(o!=34 for o,_ in tail):
            regions.append({"end":end,"status":"UNSUPPORTED_TAIL_OR_GUARD"});continue
        wires={q:q for q in set(m['a']+m['b']+m['t'])}
        for _,(a,b) in tail:
            for k in wires:
                if wires[k]==a:wires[k]=b
                elif wires[k]==b:wires[k]=a
        controls={wires[q] for q in m['a']+m['b']}
        targets={wires[q]:j for j,q in enumerate(m['t'])}
        cursor=ordinals[:];pending=targets.copy();reason="HORIZON";got=[]
        for i in range(end,min(end+horizon,len(op))):
            o=int(op[i]);base=o&127
            if o&128 or o==1:reason="GUARD";break
            k=(base&48)//16
            qs=[int(c[z][cursor[k]]) for z in {0:[],1:[7],2:[5,6],3:[2,3,4]}[k]]
            if k:cursor[k]+=1
            writes={17:qs,33:qs[1:],34:qs,49:qs[2:],50:qs[1:],80:qs}.get(base,[])
            if controls.intersection(writes):reason="INPUT_CHANGED";break
            for q in qs:
                if q not in pending:continue
                j=pending.pop(q)
                if base==80:
                    got.append({"coordinate":j,"physical_target":q,"measurement_gate":i})
            if not pending:reason="ALL_TARGETS_TOUCHED";break
        row={"start":r['start'],"end":end,"degree":m['degree'],"status":reason,"eligible":got}
        regions.append(row)
        if got:matches.append(row)
    return {"source_sha256":sha(source),"regions":len(regions),"screened":sum(x['status']!="UNSUPPORTED_TAIL_OR_GUARD" for x in regions),"eligible_regions":len(matches),"eligible_coordinates":sum(len(x['eligible']) for x in matches),"matched":matches,"termination_counts":{k:sum(r['status']==k for r in regions) for k in sorted({r['status'] for r in regions})}}
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for x in ('source','models','result'):p.add_argument(x)
    a=p.parse_args()
    out=screen(a.source,json.load(open(a.models)))
    Path(a.result).write_text(json.dumps(out,indent=2)+'\n')
    print({k:v for k,v in out.items() if k!='matched'})
