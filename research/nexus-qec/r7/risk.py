"""Re-account the d51 terminal-memory extension against frozen R6 receipts."""
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
CERT = ROOT/"qos-nexus-qec-r6/certificate"
TARGET = Fraction(1,10**23)


def check(valid, reason):
    if not valid:
        raise ValueError(reason)


def audit(folder):
    pins = json.loads((ROOT/"sources.json").read_text())
    old = new = finite = Fraction(0)
    for basis in "xz":
        parent = CERT/f"optimized-{basis}51.json"
        check(hashlib.sha256(parent.read_bytes()).hexdigest() ==
              pins[str(parent.relative_to(ROOT))], "R6 changed")
        prior = json.loads(parent.read_bytes())
        row = json.loads((Path(folder)/f"{basis}.json").read_bytes())
        check(row["passed"] is True and row["steps"] == 160 and prior["steps"] == 128,
              "recurrence depth")
        for key in ("basis", "distance", "physical_qubits", "physical_location_census",
                    "extraction_schedule_source_sha256", "r1_circuit_sha256", "new_graph_sha256",
                    "native_source_sha256", "tail_factor", "terminal_tail_steps", "projection",
                    "vertices", "edges", "strict_pair_corrections", "oriented_triangles",
                    "oriented_quadrangles", "shortest_logical_boundary_path"):
            check(row[key] == prior[key], "model mismatch: "+key)
        check(row["basis"] == basis and row["distance"] == 51, "axis")
        for r in [prior,row]:
            prefix = Fraction(r["finite_upper"])
            tail = Fraction(r["tail_upper"])
            check(0 < prefix < 1 and 0 <= tail < 1 and
                  tail == min(Fraction(r["old_unfocused_tail_upper"]),
                              Fraction(r["terminal_focused_tail_upper"])) and
                  prefix+tail == Fraction(r["per_memory_upper"]) and
                  (prefix+tail)*10**7 == Fraction(r["one_basis_10M_union_upper"]), "aggregation")
        check(Fraction(row["finite_upper"]) >= Fraction(prior["finite_upper"]), "prefix")
        old += Fraction(prior["per_memory_upper"])
        new += Fraction(row["per_memory_upper"])
        finite += Fraction(row["finite_upper"])
    prior_risk, risk, floor = [min(1,x*10**7) for x in (old,new,finite)]
    return dict(previous_upper=str(prior_risk), extended_upper=str(risk), target=str(TARGET),
                relative_reduction=float(1-risk/prior_risk), upper_display=float(risk),
                pass_target=risk <= TARGET, remaining_factor=float(risk/TARGET),
                same_prefix_zero_tail_factor=float(floor/TARGET))


if __name__ == "__main__":
    print(json.dumps(audit(sys.argv[1]), indent=2))
