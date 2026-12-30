"""Reproduce the full unmodified CLI or replay both archived failure batches."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ARCHIVE = HERE.parent / "replay"
BASE = json.loads((ARCHIVE / "r13multi-301230114500-receipt.json").read_text())


def check_inputs(kit, circuit):
    verifier = kit / "verifiers/dqi/verify_submission_dqi.py"
    for label, path in (("native", kit / "kickmix/kickmix.so"),
                        ("verifier", verifier), ("circuit", circuit)):
        with path.open("rb") as src:
            if hashlib.file_digest(src, "sha256").hexdigest() != BASE[label + "_sha256"]:
                raise ValueError(f"{label} digest mismatch")
    return verifier


def compare(result):
    expected = json.loads((HERE / "official-cli.json").read_text())
    for key, value in expected.items():
        if result.get(key) != value:
            raise ValueError(f"official replay differs at {key}")


def failures(circuit):
    import numpy as np
    import kickmix as km
    from dqi import verify_submission_dqi as off

    c = km.Circuit.from_file(str(circuit), format="kmb")
    spec = off.ProblemSpecDQI.benchmark_instance(num_shots=102400)
    tables = off.FieldTables(km.GF2Field(spec.degree))
    p = off.optimal_dqi_weights(spec.m, spec.max_errors, spec.degree, spec.r)**2
    q, m, a = off.validate_registers(c, spec)
    q, m = km.array(q), km.array(m)
    result = []
    for name in ("r13", "geo"):
        case = json.loads((ARCHIVE / f"{name}-failed-case-receipt.json").read_text())
        i, lane = case["source_batch"], case["source_lane"]
        row = BASE["batches"][i]
        s, b, y = off.sample_shots(spec, tables, np.random.default_rng(row["input_rng"]), 2048, p)
        sim = km.Simulator(batch_size=2048, seed=row["sim_seed"])
        sim.use_same_registers_as(c)
        qi, bi = off.to_bits(s, 12), off.to_bits(b, 12)
        sim.write_across_shots(q, qi)
        sim.write_across_shots(m, bi)
        sim.do(c)
        syn = sim.read_across_shots(q) ^ qi
        anc = sim.read_across_shots(a)
        mask = sim.read_across_shots(m) ^ bi
        phase = (sim.read_phase_flipped_across_shots() ^ y).reshape(-1)
        mismatches = np.flatnonzero(syn[:, lane]).tolist()
        if (mismatches != case["results"]["r13"]["value_syndrome_bit_error_indices"]
                or np.flatnonzero(syn.any(axis=0)).tolist() != row["value_error_indices"]
                or anc.any() or mask.any() or phase.any()):
            raise ValueError(f"changed failure pattern in batch {i}")
        result.append(dict(source=name, batch=i, lane=lane, weight=case["weight"],
                           syndrome_bit_errors=len(mismatches), ancilla_errors=0,
                           mask_errors=0, raw_phase_errors=0, shots=2048))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kit", type=Path)
    parser.add_argument("circuit", type=Path)
    parser.add_argument("--failures", action="store_true")
    args = parser.parse_args()
    kit, circuit = args.kit.resolve(), args.circuit.resolve()
    verifier = check_inputs(kit, circuit)
    paths = [str(kit / k) for k in ("kickmix", "verifiers")]
    if args.failures:
        sys.path[:0] = paths
        result = failures(circuit)
    else:
        env = dict(os.environ, PYTHONPATH=os.pathsep.join(paths), MALLOC_ARENA_MAX="1",
                   MALLOC_TRIM_THRESHOLD_="131072", OPENBLAS_NUM_THREADS="1",
                   OMP_NUM_THREADS="1", MKL_NUM_THREADS="1")
        cmd = [sys.executable, str(verifier), str(circuit), "--format", "kmb",
               "--max-workers", "1", "--num-shots", "102400", "--batch-size", "2048",
               "--seed", str(BASE["seed_sequence"])]
        result = json.loads(subprocess.check_output(cmd, cwd=kit, env=env))
        compare(result)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
