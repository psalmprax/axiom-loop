"""Cheap input ordering and a learned expected-utility head for bounded probes."""
import numpy as np
from .predictive_queries import softmax


def diversity(queries):
    # Prefer broad support for sign and parity filters, breaking ties by length.
    def score(x):
        odds = sum(i % 2 for i in x)
        pos = sum(i > 0 for i in x)
        neg = sum(i < 0 for i in x)
        return 2*len(x)+len(set(x))+min(pos, neg)+min(odds, len(x)-odds)
    return list(map(score, queries))


def utility_head(z, classes, steps=80):
    """Exact expected-reward gradient over all 12 available actions.

    A perfect split stops the entire search. Give a smaller additional credit
    for partial splits. This head uses no sampled rewards or hidden judge values.
    """
    if (z.ndim != 3 or z.shape[:2] != classes.shape or min(z.shape) < 1
            or not np.isfinite(z).all() or classes.dtype.kind not in 'iu'
            or (classes < 1).any() or (classes > 8).any() or type(steps) is not int or steps < 0):
        raise ValueError('invalid latent inputs, split sizes or steps')
    reward = (classes == 8).astype(float)+classes/32
    w = np.zeros(z.shape[-1])
    for _ in range(steps):
        p = softmax(z@w)
        diff = p*(reward-(p*reward).sum(axis=1, keepdims=True))
        w += np.einsum('ij,ijk->k', diff, z)/len(z)
    return w
