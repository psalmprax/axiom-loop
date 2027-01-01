"""One-factor-at-a-time synthetic profile sensitivity, held-out seeds."""
from dataclasses import replace,asdict
import argparse,json
from pathlib import Path
from hardware import PROFILES,experiment,require

base=PROFILES[1]
PANEL=(
    base,
    replace(base,name="faster_measure_reset",measure_ns=300,reset_ns=300),
    replace(base,name="higher_coherence",t1_ns=300000,t2_ns=250000),
    replace(base,name="lower_cx_error",cx_p=.001),
    replace(base,name="lower_readout_reset_error",readout_p=.002,reset_p=.001),
    replace(base,name="combined_intervention",measure_ns=300,reset_ns=300,t1_ns=300000,t2_ns=250000,
            h_p=.0001,cx_p=.001,readout_p=.002,reset_p=.001),
)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--shots",type=int,default=16384)
    a=p.parse_args()
    require(0<a.shots<=100000,"shot budget")
    rows=[]
    for i,profile in enumerate(PANEL):
        for d in (5,9):
            for j,b in enumerate("xz"):
                r=experiment(b,d,profile,a.shots,20270201+i*10000+d*10+j)
                rows.append(r);print(profile.name,b,d,r["failures"],flush=True)
                a.out.write_text(json.dumps(dict(scope="Synthetic one-factor interventions, no actual hardware calibration or achieved engineering changes.",
                                                  profiles=[asdict(p) for p in PANEL],rows=rows),indent=2)+"\n")
