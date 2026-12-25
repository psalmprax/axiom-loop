"""Small fixed-feature readout experiment, not an ArtCog implementation.

Cumulative ridge regression learns new labels without backpropagation while
retaining sufficient statistics. This is ordinary linear algebra; it is not
a continual-learning solution for an entire language model.
"""
from __future__ import annotations

import argparse
import json
import time
from dataclasses import dataclass

import numpy as np


@dataclass
class RidgeReadout:
    features: int
    classes: int
    regularization: float = 1.0

    def __post_init__(self):
        if self.features < 1 or self.classes < 2:
            raise ValueError("invalid dimensions")
        if not np.isfinite(self.regularization) or self.regularization <= 0:
            raise ValueError("regularization must be finite and positive")
        self.gram = np.eye(self.features, dtype=np.float64) * self.regularization
        self.cross = np.zeros((self.features, self.classes), dtype=np.float64)
        self.count = 0

    def update(self, x, y):
        x = np.asarray(x, dtype=np.float64)
        y = np.asarray(y)
        if x.ndim != 2 or x.shape[1] != self.features or not np.isfinite(x).all():
            raise ValueError("invalid features")
        if y.ndim != 1 or len(y) != len(x) or y.dtype.kind not in "iu":
            raise ValueError("invalid labels")
        if (y < 0).any() or (y >= self.classes).any():
            raise ValueError("class out of range")
        onehot = np.eye(self.classes)[y]
        with np.errstate(over="raise", invalid="raise"):
            gram = self.gram + x.T @ x
            cross = self.cross + x.T @ onehot
        if not np.isfinite(gram).all() or not np.isfinite(cross).all():
            raise ValueError("nonfinite accumulated statistics")
        self.gram, self.cross = gram, cross
        self.count += len(x)

    def coefficients(self):
        return np.linalg.solve(self.gram, self.cross)


def feature_map(x, rng, width):
    """Fixed random tanh features; excludes fitting or tuning the feature map."""
    x = np.asarray(x, dtype=np.float64) / 16.0
    projection = rng.normal(0.0, 0.5, (x.shape[1], width - 1))
    bias = rng.normal(0.0, 0.2, width - 1)
    return np.column_stack((np.ones(len(x)), np.tanh(x @ projection + bias)))


def study(seed, width=128, batch=32):
    from sklearn.datasets import load_digits
    from sklearn.model_selection import train_test_split
    data = load_digits()
    rng = np.random.default_rng(seed)
    train, test = train_test_split(np.arange(len(data.target)), test_size=0.25,
                                   stratify=data.target, random_state=seed)
    X = feature_map(data.data, rng, width)
    Y = data.target.astype(int)
    a, b = X[train], Y[train]
    onehot = np.eye(10)[b]
    state = RidgeReadout(width, 10)
    times = {"online": [], "batch": []}
    max_err = 0.0
    prediction_agreement = 0
    predictions = 0
    refit_rows = 0
    first_acc = last_acc = None
    for step, end in enumerate(range(batch, len(a) + batch, batch)):
        end = min(end, len(a))
        start = step * batch
        for arm in (("online", "batch") if step % 2 == 0 else ("batch", "online")):
            t = time.perf_counter_ns()
            if arm == "online":
                state.update(a[start:end], b[start:end])
                online = state.coefficients()
            else:
                full = np.linalg.solve(np.eye(width) + a[:end].T @ a[:end],
                                       a[:end].T @ onehot[:end])
                refit_rows += end
            times[arm].append(time.perf_counter_ns() - t)
        p, q = X[test] @ online, X[test] @ full
        max_err = max(max_err, float(np.max(np.abs(p - q))))
        prediction_agreement += int(np.sum(np.argmax(p, axis=1) == np.argmax(q, axis=1)))
        predictions += len(test)
        accuracy = float(np.mean(np.argmax(p, axis=1) == Y[test]))
        if first_acc is None:
            first_acc = accuracy
        last_acc = accuracy
    assert state.count == len(a)
    return {"seed": seed, "train_rows": len(a), "test_rows": len(test),
            "updates": len(times["online"]), "first_accuracy": first_acc,
            "last_accuracy": last_acc, "max_logit_error": max_err,
            "matching_predictions": prediction_agreement, "total_predictions": predictions,
            "online_rows_read": state.count, "batch_rows_read": refit_rows,
            "online_update_solve_ms": sum(times["online"]) / 1e6,
            "batch_refit_solve_ms": sum(times["batch"]) / 1e6,
            "statistics_bytes": state.gram.nbytes + state.cross.nbytes,
            "stored_training_feature_label_bytes": a.nbytes + b.nbytes}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--study", action="store_true")
    args = parser.parse_args()
    if not args.study:
        parser.error("specify --study")
    from threadpoolctl import threadpool_limits
    with threadpool_limits(limits=1):
        studies = [study(seed) for seed in (2512, 2513, 2514)]
    print(json.dumps({"mode": "measured_local_digits", "width": 128,
                      "batch": 32, "regularization": 1.0, "studies": studies}, indent=2))
    if any(s["max_logit_error"] > 1e-8 or s["matching_predictions"] != s["total_predictions"]
           for s in studies):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
