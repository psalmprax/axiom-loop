"""Aggregate sanity replay; does not replace full state resimulation."""
import json,math
from pathlib import Path
from statistics import median
root=Path(__file__).parent/"evidence"
for name in ("efficiency-initial.json","efficiency-confirm.json","efficiency-final.json"):
    d=json.loads((root/name).read_text());assert d["qubits"]==10_000_000 and d["trial_count"]==9 and len(d["panels"])==6
    for p in d["panels"]:
        times=p["seconds"];assert p["all_counts_equal"] and p["all_output_bytes_verified"]==10_000_000*9*len(times)
        assert len(p["adaptive_accounted_resident_bytes"])==9
        for k,t in times.items():
            assert len(t)==9 and all(math.isfinite(x) and x>0 for x in t)
            assert median(t)==p["median_seconds"][k]
            if k!="adaptive":
                assert math.isclose(p["adaptive_speedup"][k],median(t)/median(times["adaptive"]),rel_tol=1e-14)
                assert p["adaptive_wins"][k]==sum(a<b for a,b in zip(times["adaptive"],t))
        if name=="efficiency-final.json":assert p["adaptive_speedup"]["flat_native"]>1.111
    cp=d["checkpoints"];assert cp["full_output_equal"]
    for k,t in cp["trials"].items():
        assert len(t)==5
        for f in ("bytes","save_seconds","restore_readout_seconds"):
            assert median([r[f] for r in t])==cp["median"][k][f]
print("Three campaigns, 18 panels: medians, wins, output census and checkpoint summaries verified.")
