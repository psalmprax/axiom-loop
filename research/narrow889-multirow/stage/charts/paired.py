"""Paired native comparison on archived errors and two structured panels."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import numpy as np

PANELS = (
    ("peer/independent-stress-panel.npz", 3012301823,
     "005a89b0042420e47b9a4545370c425d946a29fbd775a5b386e3dd84dc4a2742"),
    ("chart/frozen.npz", 301230124820,
     "feda2c581a0443f4f2de2c90d53dd388b817c8331fe3a4351dfff9f56766b523"),
)


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def compare(kit, delivery, circuit):
    if (digest(kit / "kickmix/kickmix.so") != "c66b3216c4029e0cdfd09054306aa0feadf53ab2f50c1164e37f752874e5005e"
            or digest(kit / "verifiers/dqi/verify_submission_dqi.py") != "f14274bc0943fb9769ddb01131be6063191a15009fe1caf1d4bdd9fd25194e65"):
        raise ValueError("unexpected verifier kit")
    sys.path[:0] = [str(kit / "kickmix"), str(kit / "verifiers")]
    import kickmix as km
    from dqi import verify_submission_dqi as off

    c = km.Circuit.from_file(str(circuit), format="kmb")
    spec = off.ProblemSpecDQI.benchmark_instance(num_shots=102400)
    q, b, anc = off.validate_registers(c, spec)
    q, b = km.array(q), km.array(b)
    rows = {}

    def replay(name, data, seed, lane=None):
        s, masks, y = data
        sim = km.Simulator(batch_size=len(y), seed=seed, counting_operations=True)
        sim.use_same_registers_as(c)
        qi, bi = off.to_bits(s, 12), off.to_bits(masks, 12)
        sim.write_across_shots(q, qi)
        sim.write_across_shots(b, bi)
        sim.do(c)
        delta = sim.read_across_shots(q) ^ qi
        flags = {
            "syndrome": delta.any(axis=0),
            "mask": (sim.read_across_shots(b) ^ bi).any(axis=0),
            "ancilla": sim.read_across_shots(anc).any(axis=0),
            "raw_phase": (sim.read_phase_flipped_across_shots() ^ y).reshape(-1),
        }
        flags["any"] = np.logical_or.reduce(list(flags.values()))
        row = dict(shots=len(y), seed=seed,
                   errors={k: np.flatnonzero(v).tolist() for k, v in flags.items()},
                   active=int(sim.operation_statistics().num_toffoli_like))
        if lane is not None:
            row.update(lane=lane, wrong_syndrome_bits=int(delta[:, lane].sum()))
        rows[name] = row

    weights = off.optimal_dqi_weights(spec.m, spec.max_errors, spec.degree, spec.r)**2
    table = off.FieldTables(km.GF2Field(spec.degree))
    seeds = np.random.SeedSequence(301230114500, pool_size=8).generate_state(
        8 * 50, dtype=np.uint64).reshape(-1, 2, 4)
    for i, lane in ((34, 392), (44, 1873)):
        rng, sim = [int.from_bytes(x, "little") for x in seeds[i]]
        replay(str(i), off.sample_shots(spec, table, np.random.default_rng(rng),
                                        2048, weights), sim, lane)
    for path, seed, expected in PANELS:
        if digest(delivery / path) != expected:
            raise ValueError(path)
        with np.load(delivery / path, allow_pickle=False) as panel:
            replay(path, [panel[k] for k in ("syndrome", "mask", "phase")], seed)
    return dict(sha256=digest(circuit), qubits=c.num_qubits, rows=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("kit", "delivery", "circuit"):
        parser.add_argument(name, type=Path)
    print(json.dumps(compare(**vars(parser.parse_args())), indent=2))
