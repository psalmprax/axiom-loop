"""Diagnostic: replay a previously observed failing development task on a pinned baseline.
Not a fresh holdout or an unmodified official CLI result."""

import argparse
import hashlib
import json
import sys
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument("official")
p.add_argument("checkpoint")
p.add_argument("baseline")
p.add_argument("report")
p.add_argument("--failure-index", type=int, default=0)
a = p.parse_args()
root = Path(a.official)
sys.path[:0] = [str(root / "kickmix"), str(root / "verifiers/dqi")]
import kickmix as km
import verify_submission_dqi as v

record = json.loads(Path(a.checkpoint).read_text())
identity = record["identity"]
candidates = [
    row for row in record["completed"] if row["result"][0] or row["result"][1]
]
if not candidates:
    raise ValueError("no failing task")
if not 0 <= a.failure_index < len(candidates):
    raise ValueError("failure index out of bounds")
for filename, key in ((v.__file__, "verifier_sha256"), (km.__file__, "kickmix_sha256")):
    with open(filename, "rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != identity[key]:
            raise ValueError("official tool identity mismatch")
selected = candidates[a.failure_index]
task = tuple(selected["task"])
batch = identity["batch"]


class Done(Exception):
    pass


actual = []


def run(fn, tasks, workers):
    if tuple(tasks[task[0] // batch]) != task:
        raise ValueError("official derived task mismatch")
    actual.append(fn(task))
    raise Done


v._run_parallel = run
baseline = Path(a.baseline)
c = km.Circuit.from_file(str(baseline))
spec = v.ProblemSpecDQI(m=4095, n=70, degree=12, r=2016, num_shots=identity["shots"])
try:
    v.verify(
        c,
        spec,
        seed=v._initial_seed(identity["candidate_sha256"], identity["salt"]),
        batch_size=batch,
        max_workers=1,
    )
except Done:
    pass
else:
    raise RuntimeError("unexpected return")
with baseline.open("rb") as f:
    digest = hashlib.file_digest(f, "sha256").hexdigest()
report = {
    "scope": "matched diagnostic task, not independent holdout or official CLI",
    "candidate_identity": identity,
    "matched_task": list(task),
    "candidate_result": selected["result"],
    "baseline_sha256": digest,
    "baseline_result": actual[0],
    "same_shot_and_simulator_seed": True,
}
Path(a.report).write_text(json.dumps(report, indent=2) + "\n")
print(json.dumps(report), flush=True)
