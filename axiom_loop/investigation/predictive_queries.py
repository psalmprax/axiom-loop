"""Small action-conditioned latent predictor and list-query policies, NumPy only."""
from dataclasses import dataclass
import numpy as np


def describe(programs, queries):
    """Policy input. No query evaluation, splits, hidden targets or judge outputs."""
    if len(programs) != 8 or not queries:
        raise ValueError("eight programs and at least one query required")
    state = np.zeros((3, 24))
    for p in programs:
        if not 1 <= len(p) <= 5 or any(type(v) is not int or not 0 <= v < 24 for v in p):
            raise ValueError("unknown opcode")
        state[0, p[0]] += 1
        state[1, p[-1]] += 1
        state[2] += np.bincount(p, minlength=24)/len(p)
    rows = []
    for q in queries:
        if not 1 <= len(q) <= 9 or any(type(v) is not int or abs(v) > 10 for v in q):
            raise ValueError("invalid bounded query")
        x = np.asarray(q)
        d = np.diff(x)
        n = len(q)
        rows.append([n, len(set(q)), x.min(), x.max(), x.mean(), x.std(), x[0], x[-1],
                     (x == 0).sum(), (x > 0).sum(), (x < 0).sum(), (x % 2).sum(),
                     n-(x % 2).sum(), (d > 0).sum(), (d == 0).sum(), (d < 0).sum(),
                     len(set(x % 2)), len(set(abs(x))), *list(state.ravel()/8)])
    return np.asarray(rows, dtype=float)


def observation(answers):
    """Training-only target view, invariant under relabeling the program beam."""
    if len(answers) != 8 or any(a is None or len(a) > 9 for a in answers):
        raise ValueError("invalid execution target")
    from collections import Counter
    sizes = sorted(Counter(map(tuple, answers)).values(), reverse=True)
    lengths = np.bincount([len(a) for a in answers], minlength=10)
    return np.r_[sizes+[0]*(8-len(sizes)), lengths]/8


def softmax(x):
    e = np.exp(x-x.max(axis=-1, keepdims=True))
    return e/e.sum(axis=-1, keepdims=True)


def fit_target(y, rank=6):
    """Training-only PCA encoder with variance normalization and a rank check."""
    flat = y.reshape(-1, y.shape[-1])
    center = flat.mean(axis=0)
    _, s, vt = np.linalg.svd(flat-center, full_matrices=False)
    if not 1 <= rank <= len(s) or s[rank-1] <= 1e-8:
        raise ValueError("collapsed target")
    return center, vt[:rank].T * (len(flat)**.5/s[:rank])


def gradients(x, target, w, b, v):
    h = np.tanh(x @ w + b)
    delta = (h @ v-target)/len(x)
    dz = (delta @ v.T)*(1-h*h)
    return x.T @ dz, dz.sum(axis=0), h.T @ delta


@dataclass
class Predictor:
    mean: np.ndarray
    scale: np.ndarray
    center: np.ndarray
    projection: np.ndarray
    w: np.ndarray
    b: np.ndarray
    v: np.ndarray

    def encode(self, x):
        return np.tanh((x-self.mean)/self.scale @ self.w+self.b) @ self.v

    def targets(self, y):
        return (y-self.center) @ self.projection

    def stats(self, x, y):
        z = self.encode(x)
        flat = z.reshape(-1, z.shape[-1])
        eigen = np.linalg.eigvalsh(np.cov(flat.T)).clip(min=0)
        if not eigen.sum() > 0:
            raise ArithmeticError("collapsed predictor")
        p = eigen/eigen.sum()
        return dict(mse=float(np.mean((z-self.targets(y))**2)),
                    zero_mse=float(np.mean(self.targets(y)**2)),
                    effective_rank=float(np.exp(-(p*np.log(p.clip(min=1e-20))).sum())),
                    std=flat.std(axis=0).tolist())


def pretrain(x, y, seed, *, shuffle=False, epochs=18):
    """Freeze a learned target space and train a nonlinear context encoder and predictor."""
    if x.shape[:-1] != y.shape[:-1] or epochs < 1:
        raise ValueError("misaligned views or empty training")
    flat = x.reshape(-1, x.shape[-1])
    target = y.reshape(-1, y.shape[-1])
    center, projection = fit_target(target)
    mean, scale = flat.mean(axis=0), flat.std(axis=0).clip(min=.05)
    inputs = (flat-mean)/scale
    labels = (target-center) @ projection
    if shuffle:
        labels = np.random.default_rng(seed+1070).permutation(labels)
    rng = np.random.default_rng(seed)
    w = rng.normal(size=(flat.shape[-1], 48))/np.sqrt(flat.shape[-1])
    b = np.zeros(48)
    v = rng.normal(size=(48, labels.shape[-1]))/np.sqrt(48)
    params = w, b, v
    m, s = ([np.zeros_like(p) for p in params] for _ in range(2))
    t = 0
    for _ in range(epochs):
        order = rng.permutation(len(flat))
        for i in range(0, len(flat), 256):
            t += 1
            j = order[i:i+256]
            for k, g in enumerate(gradients(inputs[j], labels[j], *params)):
                m[k] = .9*m[k]+.1*g
                s[k] = .999*s[k]+.001*g*g
                params[k][:] -= .004*(m[k]/(1-.9**t))/(np.sqrt(s[k]/(1-.999**t))+1e-8)
    return Predictor(mean, scale, center, projection, w, b, v)


def supervised(z, utility, w, steps=1):
    """Distill a uniform distribution over all actions tied for maximum utility."""
    desired = (utility == utility.max(axis=1, keepdims=True)).astype(float)
    desired /= desired.sum(axis=1, keepdims=True)
    for _ in range(steps):
        w = w+.35*np.einsum('ij,ijk->k', desired-softmax(z@w), z)/len(z)
    return w


def relative_update(z, w, ref, old, actions, reward, method):
    """RLOO or a group-normalized clipped objective with exact categorical KL."""
    if method not in ('rloo', 'group') or reward.shape != actions.shape or actions.shape[1] < 2:
        raise ValueError("invalid policy update")
    p = softmax(z@w)
    rows = np.arange(len(p))[:, None]
    selected = p[rows, actions]
    adv = reward-reward.mean(axis=1, keepdims=True)
    if method == 'rloo':
        adv *= actions.shape[1]/(actions.shape[1]-1)
    else:
        adv /= reward.std(axis=1, keepdims=True).clip(min=1e-8)
        ratio = selected/old[rows, actions]
        active = np.where(adv >= 0, ratio <= 1.2, ratio >= .8)
        adv *= ratio*active
    counts = np.zeros_like(p)
    np.add.at(counts, (rows, actions), adv/actions.shape[1])
    direction = counts-p*counts.sum(axis=1, keepdims=True)
    log_ratio = np.log(p.clip(min=1e-30)/ref.clip(min=1e-30))
    direction -= .03*p*(log_ratio-(p*log_ratio).sum(axis=1, keepdims=True))
    return np.einsum('ij,ijk->k', direction, z)/len(z)


def compare(z, utility, reward, seed, passes=5):
    """Each arm starts from one teacher checkpoint. Track actual sampled rewards."""
    start = supervised(z, utility, np.zeros(z.shape[-1]), 10)
    models, ledger = dict(start=start), {}
    for mode in ('sft', 'rloo', 'group'):
        rng = np.random.default_rng(seed)
        w = start.copy()
        mixed = calls = updates = 0
        for _ in range(passes):
            for batch in np.array_split(rng.permutation(len(z)), max(1, len(z)//32)):
                inputs, labels = z[batch], reward[batch]
                old = softmax(inputs@w)
                ref = softmax(inputs@start)
                u = rng.random((len(batch), 8, 1))
                actions = (u > np.cumsum(old, axis=1)[:, None, :]).sum(axis=2).clip(max=old.shape[1]-1)
                r = np.take_along_axis(labels, actions, axis=1)
                mixed += int(np.count_nonzero(np.ptp(r, axis=1)))
                calls += r.size
                if mode == 'sft':
                    # Use teacher split counts only, without looking at reward.
                    w = supervised(inputs, utility[batch], w)
                    updates += 1
                else:
                    for _ in range(1 if mode == 'rloo' else 3):
                        w += .25*relative_update(inputs, w, ref, old, actions, r, mode)
                        updates += 1
        models[mode] = w
        ledger[mode] = dict(mixed_groups=mixed, groups=passes*len(z),
                            sampled_rewards=calls, updates=updates,
                            teacher_actions=passes*utility.size if mode == 'sft' else 0)
    return models, ledger


def select_probe(programs, queries, scores, execute):
    """Stop when all eight responses differ. Otherwise use the canonical best split.

    Evaluation order may change *which* perfect split wins. Its answer still
    identifies the source uniquely. No hidden oracle is consulted here.
    """
    if (len(programs) != 8 or not queries or np.shape(scores) != (len(queries),)
            or not np.isfinite(scores).all()):
        raise ValueError("invalid ranking")
    best, used = None, 0
    for j in np.argsort(-np.asarray(scores, dtype=float), kind='stable').tolist():
        answers, distinct = [], set()
        for p in programs:
            out = execute(p, queries[j])
            used += 1
            if out is None:
                raise ValueError("invalid query result")
            answers.append(out)
            distinct.add(tuple(out))
            # Every unseen answer can introduce at most one class. Respect
            # canonical ties unless a perfect separator has already been found.
            upper = len(distinct)+len(programs)-len(answers)
            if best is not None and (upper, -j) <= best[:2]:
                break
        else:
            best = (len(distinct), -j, answers)
            if len(distinct) == len(programs):
                break
    return -best[1], best[2], used
