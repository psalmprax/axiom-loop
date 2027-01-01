"""Optional Python HOST subprocess client for NEXUS-QOS distributed parity.

This is not a native guest Python runtime or a quantum simulation API.
The actual network service and exact admission checks execute in Rust.
"""
from pathlib import Path
import json
import subprocess


def run(binary: Path, n: int, mask: int, workers: int, shards: int, checkpoint: Path,
        *, fault_first: str = "none") -> dict:
    if any(type(x) is not int for x in (n, mask, workers, shards)):
        raise ValueError("integer workload required")
    if not 1 <= n <= 100_000_000 or not 0 <= mask < 2**64 or not 2 <= workers <= 16 or not workers <= shards <= min(n, 1024):
        raise ValueError("workload outside documented bounds")
    if fault_first not in {"none", "corrupt", "disconnect"}:
        raise ValueError("unknown fault mode")
    completed = subprocess.run(
        [str(binary.resolve()), "run", "--n", str(n), "--mask", str(mask),
         "--workers", str(workers), "--shards", str(shards), "--checkpoint",
         str(checkpoint.resolve()), "--fault-first", fault_first],
        capture_output=True, check=True, timeout=60, text=True,
    )
    receipt = json.loads(completed.stdout)
    expected = {"n": n, "mask": mask, "workers": workers, "shards": shards, "scope": "host_loopback_classical_parity"}
    if any(type(receipt.get(k)) is not type(v) or receipt[k] != v for k,v in expected.items()):
        raise RuntimeError("child receipt input mismatch")
    if not all(type(receipt.get(k)) is int and receipt[k] >= 0 for k in (
        "count", "fresh", "reused", "worker_refusals", "run_ns_including_spawn_network_checkpoint",
        "serial_equal_work_ns", "whole_oracle_ns")):
        raise RuntimeError("invalid child result")
    if receipt["count"] > n or receipt["fresh"] + receipt["reused"] != shards:
        raise RuntimeError("invalid child result accounting")
    return receipt
