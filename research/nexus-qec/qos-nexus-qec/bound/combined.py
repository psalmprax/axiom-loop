"""Campaign-bound minimum of proved fault-sequence and walk bounds, per fault count."""
import argparse,hashlib,json
from pathlib import Path
from fractions import Fraction as Q
from graph_bound import make_circuit,graph_from_dem
from graph_tight import upper_decimal
from unique_sequence import upper as seq_upper
from path_by_fault_count import count_bound
CAMPAIGN="6fa10691fe752b40795db1d7ead602083f68a7482a00b4fe6475e68b9015d116"
BASE_100K=Q("318887649180361110783/2500000000000000000000000")
BASE_10M=Q("2273715698333514373/6250000000000000000000")
SOURCE_PINS={"graph_bound.py":"5d2f6fc1cbe42988a37cb4d89a01b311027f69563f84ec3318e99d5675bef8c6",
"graph_tight.py":"7e16d92860dc59cae2f5e82e25cf7da8891c13bf484ef96151aeb67bf8eb6079"}
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()).hexdigest()
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(campaign,dists=(9,11,13),K=9):
    c=json.loads(Path(campaign).read_text());assert c["problem_id"]==CAMPAIGN==digest(c["problem"])
    base=c["problem"]["inputs"]["baseline"]
    for N,b in (("100000",BASE_100K),("10000000",BASE_10M)):
        v=base[N]["joint_memory_upper"];assert Q(v["numerator"],v["denominator"])==b
    import graph_bound,graph_tight
    for m in (graph_bound,graph_tight):assert sha(m.__file__)==SOURCE_PINS[Path(m.__file__).name]
    rows=[]
    for d in dists:
        per_basis=[]
        for basis in "xz":
            cir=make_circuit(basis,d);_,es,_=graph_from_dem(cir)
            seq,meta=seq_upper(cir,d,es,K);seq=dict(seq)
            paths=[count_bound(cir,d,es,t) for t in (24,28,30,32,40,48)]
            # Every walk proof bounds the same witness event (for fixed k).
            # Independent minima over exact proved bounds are valid.
            terms=[];total=Q(0)
            for k in range((d+1)//2,32):
                walk=min(p[2].get(k,Q(0)) for p in paths)
                sequence=seq.get(k)
                chosen=min(sequence,walk) if sequence is not None else walk
                terms.append({"k":k,"path_upper":str(walk),"sequence_upper":str(sequence) if sequence is not None else None,"chosen":str(chosen)})
                total+=chosen
            tail=min(p[3] for p in paths);total+=tail;per_basis.append(total)
            row={"basis":basis,"distance":d,"terms":terms,"tail":str(tail),"upper":str(total),"upper_decimal":upper_decimal(total),"sequence_meta":meta,
                  "path_trials":[p[0] for p in paths],"physical_per_logical":2*d*d-1}
            rows.append(row);print(d,basis,row["upper_decimal"],flush=True)
        for N in (100000,10000000):
            v=N*sum(per_basis);rows[-1][f"joint_{N}"]=str(v);rows[-1][f"joint_{N}_percent_upper"]=upper_decimal(100*v)
            rows[-1][f"joint_{N}_accepted"]=v<Q(1,2000)
        print(d,rows[-1]["joint_10000000_percent_upper"],flush=True)
    return {"passed":True,"campaign_id":CAMPAIGN,"campaign_sha256":sha(campaign),"source_pins":SOURCE_PINS,
            "baseline_100k":str(BASE_100K),"baseline_10m":str(BASE_10M),"scope":"Same independent phenomenological memory noise p=.001 X/Z data and readout, ideal gates/reset, cardinality-first random tie decoder. Geodesic correction-only segments collapsed, distinct fault sequences overcounted. No hardware guarantee.",
            "rows":rows}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--campaign",type=Path,required=True);p.add_argument("--out",type=Path,required=True);p.add_argument("--distances",nargs="+",type=int,default=[9,11,13]);p.add_argument("--K",type=int,default=9);args=p.parse_args()
    o=run(args.campaign,args.distances,args.K);args.out.write_text(json.dumps(o,indent=2)+"\n")
