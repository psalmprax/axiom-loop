"""Independent aggregate receipt sanity check, not a resimulation/attestation."""
import json,math
from pathlib import Path
root=Path(__file__).parent/"evidence"
for f in ("10m-cpu.json","10m-native-cpu.json"):
    d=json.loads((root/f).read_text());m=d["memory"];p=d["product"];b=d["bell"];n=10_000_000
    assert (m["capacity"],m["allocated"],m["verified_unique_handles"],p["full_state_sweep"])==(n,)*4
    assert m["resident_array_bytes"]==9*n and m["after_release"]["active"]==0 and m["stale_rejected"]
    assert m["billion_sparse_boundary"]["capacity"]==1_000_000_000 and m["billion_sparse_boundary"]["active"]==1
    assert p["gate_applications"]==n*p["gates_per_qubit"]==360_000_000 and p["flat_state_disagreements"]==0 and p["max_bloch_error"]<1e-12
    assert p["measurement"]["zero"]+p["measurement"]["one"]==n
    assert p["dense_state_bytes"]==32*n and p["vqc_state_bytes"]==n
    assert b["pairs"]==n//2 and b["bell_counts"]==[0,0,0,n//2] and b["xx_minus"]==b["zz_minus"]==n//2
    assert b["measurement"]["outcomes"]==b["independent_readback"] and b["measurement"]["parity_violations"]==0 and sum(b["independent_readback"])==n//2 and b["independent_readback"][0]==b["independent_readback"][3]==0
    assert len(b["independent_pair_circuits"])==8 and all(x["exact_basis_certificate"] for x in b["independent_pair_circuits"])
    assert d["checkpoint"]["all_slots_verified"] and len(d["checkpoint"]["sha256"])==64 and not d["environment"]["physical_qpu"]
    for k,t in p["timing_seconds"].items():assert len(t)==3 and all(math.isfinite(x) and x>0 for x in t) and sorted(t)[1]==p["median_seconds"][k]
for f in ("fused-cpu.json","fused-native-cpu.json"):
    d=json.loads((root/f).read_text());assert d["qubits"]==d["full_sweep"]==10_000_000 and d["logical_gates_per_trial"]==120_000_000 and d["flat_disagreements"]==0 and d["max_bloch_error"]<1e-12
    for k,t in d["seconds"].items():assert len(t)==5 and all(math.isfinite(x) and x>0 for x in t) and sorted(t)[2]==d["median_seconds"][k]
print("Four benchmark receipts: census, distributions, exact certificate declarations and timing summaries consistent.")
