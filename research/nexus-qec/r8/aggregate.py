"""Combine independently proved X/Z axes using exact rational arithmetic."""
from fractions import Fraction
import argparse
import hashlib
import json
from pathlib import Path
from ladder import Upper
from certificate import require


def read_axis(path):
    row=json.loads(Path(path).read_text())
    d=row["distance"]
    require(type(d) is int and d>=3 and d%2==1 and row["physical_qubits"]==2*d*d-1
            and row["shortest_path"]>=d and 0<row["row_norm"]<10**9
            and row["basis"] in ("x","z") and 0<row["classes"]<=2*row["edges"],"axis profile")
    p=Fraction(row["per_memory_upper"])
    require(0<p<=1 and Fraction(row["union_10M"])==min(1,p*10**7),"axis arithmetic")
    for k in ("circuit_sha256","projection_sha256","weights_sha256","quotient_sha256","vector_sha256"):
        v=row[k];require(len(v)==64 and all(c in "0123456789abcdef" for c in v),"axis hash")
    return row,p


def union(paths):
    rows=[read_axis(p) for p in paths]
    require(len(rows)==2 and {r["basis"] for r,_ in rows}=={"x","z"}
            and len({r["distance"] for r,_ in rows})==1,"compatible axes")
    d=rows[0][0]["distance"]
    p=min(1,sum(q for _,q in rows)*10**7)
    decimal=Upper.from_fraction(p)
    return dict(distance=d,physical_per_memory=2*d*d-1,
                physical_slots_10M=(2*d*d-1)*10**7,
                union_10M_probability=str(p),
                probability_upper_outward=decimal.json(),
                percent_upper_outward=decimal.times(100).json(),
                meets_original_1e_21_percent=p<=Fraction(1,10**23),
                scope="direct projected-MWPM terminal readouts; actual independent categorical p=.001 native circuits; no outer preparation, arbitrary live algorithm or physical hardware claim",
                source_sha256={r["basis"]:hashlib.sha256(Path(path).read_bytes()).hexdigest()
                               for path,(r,_) in zip(paths,rows)})


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("axes",nargs=2,type=Path)
    print(json.dumps(union(p.parse_args().axes),indent=2))
