"""Aggregate the two fresh high-distance certificate arms without extrapolation."""
import argparse
from fractions import Fraction
import json
from pathlib import Path


def union(paths):
    rows=[json.loads(Path(p).read_text()) for p in paths]
    if (len(rows)!=2 or {r["basis"] for r in rows}!={"x","z"}
            or len({r["distance"] for r in rows})!=1
            or len({r["physical_qubits"] for r in rows})!=1):
        raise ValueError("incompatible axes")
    for row in rows:
        finite=Fraction(row["finite"]);tail=Fraction(row["tail"])
        if (row["shortest_path"]<row["distance"] or finite<0 or tail<0 or
                min(1,finite+tail)!=Fraction(row["risk_upper"])):
            raise ValueError("bad bound arithmetic")
    upper=min(Fraction(1),sum(Fraction(r["risk_upper"]) for r in rows)*10**7)
    return dict(distance=rows[0]["distance"],physical_per_memory=rows[0]["physical_qubits"],
                physical_slots_10M=rows[0]["physical_qubits"]*10**7,
                upper_display=float(upper),risk_upper=str(upper),target_met=upper<=Fraction(1,10**23),
                scope="direct projected-MWPM terminal memories with independent categorical p=.001 noise, union across two bases")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("axis",nargs=2)
    print(json.dumps(union(p.parse_args().axis),indent=2))
