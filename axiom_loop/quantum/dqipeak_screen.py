"""Conservative rank obstruction for linear quotient of R20 nonlinear peaks.
Full rank is not a qubit lower bound for nonlinear representations.
"""
import argparse,json
from pathlib import Path
from .official_gate import sha
from .controller import atomic

def rank(vectors):
    p={}
    for v in vectors:
        while v:
            k=v.bit_length()-1
            if k not in p:p[k]=v;break
            v^=p[k]
    return len(p)

def read_gate(line):
    parts=line.split();return parts[1],tuple(int(x) for x in parts[2:] if x.isdigit())
def screen(core,hmr,zeros):
    n=900;rows=[1<<i for i in range(n)];controls=[];seen_phase=False
    for line in Path(core).open():
        op,qs=read_gate(line)
        if op=='Z':seen_phase=True;continue
        if seen_phase:raise ValueError("nonlinear gate after phase")
        if op=='CX':a,b=qs;rows[b]^=rows[a]
        elif op=='SWAP':a,b=qs;rows[a],rows[b]=rows[b],rows[a]
        elif op=='CCX':a,b,_=qs;controls.extend((rows[a],rows[b]))
        else:raise ValueError(op)
    measured=[]
    for line in Path(hmr).open():
        op,qs=read_gate(line)
        if op=='HMR':measured.append(qs[0])
        elif op!='Z':raise ValueError(op)
    if len(set(measured))!=60 or len(controls)!=3276 or len(zeros)!=12:raise ValueError("unexpected source range")
    live=((1<<n)-1)^sum(1<<i for i in zeros);surv=[rows[i] for i in range(n) if i not in measured]
    return dict(core_sha256=sha(core),hmr_sha256=sha(hmr),source_width=n,initial_live=live.bit_count(),
        controls_rank=rank(controls),survivor_rank=rank(surv),control_survivor_rank=rank(controls+surv),
        restricted_live_rank=rank(v&live for v in controls+surv),late_control_survivor_rank=rank(controls[420:]+surv),
        qualification='Obstruction to static linear quotient preserving all original control forms and survivors; does not rule out nonlinear, phase-aware or dynamic synthesis.')
def main():
    a=argparse.ArgumentParser();a.add_argument('quantum_root');a.add_argument('output');x=a.parse_args();r=Path(x.quantum_root)
    data={'forward':screen(r/'r19/long-core.tsv',r/'r20/forward-hmr.tsv',[874,881,884,886,887,888,889,890,891,892,893,894]),
          'reverse':screen(r/'r20/reverse-core.tsv',r/'r20/reverse-hmr.tsv',[842,844,857,858,862,864,867,868,886,887,891,899])}
    atomic(x.output,data);print(json.dumps(data,indent=2))
if __name__=='__main__':main()
