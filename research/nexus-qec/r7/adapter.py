"""Eighth NEXUS-QOS track. Invoke with the pinned R6 transactional engine."""
from pathlib import Path
import hashlib
import json
import logical as model
from flows import verify_live
import numpy
import pymatching
import stim

SHOTS = 32768
SCOPE = ("d3 three patches, remote CX 0->2 preserving lane 1, line couplings; "
         "one extraction per logical CX, three rounds before and including final recovery; "
         "native X reset/readout available, independent p=.001 R5 locations, X/Z block failure")


def baseline_config():
    return dict(word=model.SWAP_ROUTE, native=False)


def generate(round_index, incumbent_config):
    if incumbent_config is None:
        return [baseline_config()]
    word = incumbent_config["word"]
    best = model.shortest(model.action(word))
    return [dict(word=w, native=round_index > 0) for w in best
            if len(w) < len(word) or (round_index > 0 and not incumbent_config["native"])]


def canonical_config(config):
    if (type(config) is not dict or set(config) != {"word", "native"}
            or type(config["native"]) is not bool or type(config["word"]) is not str
            or not 1 <= len(config["word"]) <= 7 or model.action(config["word"]) != model.GOAL):
        raise ValueError("outside the remote CX contract")
    return config


def experiment(config, seed):
    canonical_config(config)
    for b in "xz":
        verify_live(model.circuit(config["word"], b, config["native"]))
    rows = {b: model.run(config["word"], b, config["native"], SHOTS, seed+i)
            for i,b in enumerate("xz")}
    model.require(rows["x"]["resources"] == rows["z"]["resources"], "resource mismatch")
    return dict(config=config, seed=seed, scope=SCOPE, rows=rows,
                resources=rows["x"]["resources"],
                empirical_error=dict(shots=2*SHOTS, fails=sum(r["fails"] for r in rows.values())),
                strata={b: dict(shots=SHOTS, fails=r["fails"]) for b,r in rows.items()})


def evidence(config, seed):
    data = experiment(config, seed)
    raw = json.dumps(data, sort_keys=True, separators=(",", ":")).encode()
    return raw, dict(data, artifacts={"proof.json": hashlib.sha256(raw).hexdigest()})


def evaluate(config, seed, output_dir):
    raw, result = evidence(config, seed)
    (Path(output_dir)/"proof.json").write_bytes(raw)
    return result


def verify(config, seed, result, output_dir):
    raw, replay = evidence(config, seed)
    return (raw == (Path(output_dir)/"proof.json").read_bytes()
            and json.dumps(result, sort_keys=True) == json.dumps(replay, sort_keys=True))


def source_paths():
    root = model.ROOT
    paths = [Path(__file__).with_name("campaign.py"), Path(model.__file__), Path(__file__).with_name("flows.py"), model.R5/"extraction/schedule.py",
             model.R5/"gate/bell.py", model.R5/"gate/independent.py",
             root/"qos-nexus-qec-r6/certificate/pair_projection.py",
             root/"qos-nexus-qec/circuit/circuit_noise.py",
             root/"qos-nexus-qec-r2/circuit/projected_bound.py",
             root/"qos-nexus-qec-r2/circuit/projected_decoder.py"]
    for module in (stim, pymatching, numpy):
        base = Path(module.__file__).parent
        paths.extend([base/"__init__.py", *sorted(base.glob("*.so"))])
    return paths + [Path(pymatching.__file__).parent/"matching.py",
                    Path(numpy._core._multiarray_umath.__file__)]
