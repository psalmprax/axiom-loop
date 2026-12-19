"""Rebuild the short-program library from independent demonstration batches."""
import argparse
from pathlib import Path

from ..core import digest
from ..research.cohort import dump, load
from ..synthesis.distill import distill


def compact(data):
    ids = data.pop("used")
    data["meta"]["practice_digest"] = digest(ids)
    data["meta"]["practice_count"] = len(ids)
    # The complete list is only needed during cross-campaign decontamination.
    data["used"] = []
    return data


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("parent", type=Path)
    p.add_argument("dest", type=Path)
    p.add_argument("--workers", type=int, default=6)
    a = p.parse_args()
    a.dest.mkdir(parents=True, exist_ok=True)
    full = a.dest / "rank.json"
    distill(a.parent, full, a.workers, batches=100, size=10000, seed=6261071)
    dump(a.dest / "compact.json", compact(load(full)))
