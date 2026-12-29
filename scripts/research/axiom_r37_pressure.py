"""Recompute primal-dual fixed-lifetime certificates from an exact emitted ledger."""
import argparse
from collections import Counter
import hashlib
from itertools import pairwise
import json
from pathlib import Path
from axiom_loop.ir.pressure import minimum_disturbance, verify_pressure

def analyze(ledger, idle):
    lines=ledger.read_bytes()
    slots=idle.read_bytes()
    lr=[(int(q),int(a),int(b),c.decode()) for q,a,b,c in map(bytes.split,lines.splitlines())]
    ir=[(int(q),int(a),int(b)) for q,a,b in map(bytes.split,slots.splitlines())]
    intervals=[(a,b) for _,a,b,_ in lr]; extra=[(a,b) for _,a,b in ir]
    changes=Counter()
    for a,b in intervals:changes[a]+=1;changes[b]-=1
    live=peak=0;occupancy=Counter()
    for a,b in pairwise(sorted(changes)):
        live+=changes[a];occupancy[live]+=b-a;peak=max(peak,live)
    rows=[]
    for mode,available in (('dedicated',[]),('optimistic_idle',extra)):
        for cap in (60,59,54,49):
            witness,report=minimum_disturbance(intervals,available,cap)
            assert verify_pressure(intervals,available,cap,witness)==report
            rows.append({'mode':mode,'scratch_cap':cap,**report,'witness':witness})
            print(mode,cap,report,flush=True)
    return {'scope':'fixed half-open source intervals, idealized deletion bound only',
            'ledger_sha256':hashlib.sha256(lines).hexdigest(),
            'idle_sha256':hashlib.sha256(slots).hexdigest(),
            'intervals':len(intervals),'idle_intervals':len(extra),
            'peak':peak,'peak_steps':occupancy[peak],
            'over49_steps':sum(v for k,v in occupancy.items() if k>49),
            'wire_coordinate_integral':sum(k*v for k,v in occupancy.items()),
            'rows':rows}

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for a in ('ledger','idle','output'):p.add_argument(a,type=Path)
    a=p.parse_args()
    a.output.write_text(json.dumps(analyze(a.ledger,a.idle),indent=2)+'\n')
