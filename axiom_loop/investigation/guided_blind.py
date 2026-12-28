"""Hindsight-trained execution-guided value + op-policy scorer for blind long-program search.

Trained exclusively on synthetic self-generated random DSL trajectories (disjoint seeds;
zero access to held-out benchmark tasks or judge inputs).
"""
from __future__ import annotations

import math
import random
import numpy as np
from pathlib import Path
from threadpoolctl import threadpool_limits
from ..checkpoint_io import checkpoint_lock
from ..training_checkpoint import TrainingInterrupted
from . import guided_checkpoint as C
from ..research.verify import execute


def state_goal_features(state, goal, depth: int, limit: int) -> np.ndarray:
    """Exact 16-feature mirror of bridge.cpp::Trial::state_features()."""
    n_rows = len(state)
    gap_sum = exact_len = pref_mm = suff_mm = rev_mm = elem_tot = 0.0
    ms_hit = lcs_hit = scorr_sum = scorr_n = sign_ok = par_ok = 0.0
    sorted_both = mag_diff = exact_row = non_empty = 0.0
    for a, b in zip(state, goal):
        la, lb = len(a), len(b)
        gap_sum += la - lb
        if la == lb:
            exact_len += 1.0
        if la > 0:
            non_empty += 1.0
        if a == b:
            exact_row += 1.0
        ma = max((abs(v) for v in a), default=0)
        mb = max((abs(v) for v in b), default=0)
        sa_ord = all(a[j] >= a[j - 1] for j in range(1, la))
        sb_ord = all(b[j] >= b[j - 1] for j in range(1, lb))
        a_sign = b_sign = a_par = b_par = 0
        for v in a:
            a_sign |= 1 if v > 0 else (2 if v < 0 else 4)
            a_par |= 1 if (abs(v) % 2) == 0 else 2
        for v in b:
            b_sign |= 1 if v > 0 else (2 if v < 0 else 4)
            b_par |= 1 if (abs(v) % 2) == 0 else 2
        if (a_sign & b_sign) == b_sign:
            sign_ok += 1.0
        if (a_par & b_par) == b_par:
            par_ok += 1.0
        if sa_ord and sb_ord:
            sorted_both += 1.0
        mag_diff += abs(math.log1p(ma) - math.log1p(mb))
        if lb == 0:
            continue
        elem_tot += lb
        off = la - lb
        for j in range(lb):
            if j >= la or a[j] != b[j]:
                pref_mm += 1.0
            if off + j < 0 or off + j >= la or a[off + j] != b[j]:
                suff_mm += 1.0
            rj = la - 1 - j
            if rj < 0 or rj >= la or a[rj] != b[j]:
                rev_mm += 1.0
        used = [False] * la
        for v in b:
            for k in range(la):
                if not used[k] and a[k] == v:
                    used[k] = True
                    ms_hit += 1.0
                    break
        dp = [0] * (lb + 1)
        for k in range(la):
            prev_diag = 0
            for j in range(lb):
                tmp = dp[j + 1]
                if a[k] == b[j]:
                    dp[j + 1] = prev_diag + 1
                else:
                    if dp[j] > dp[j + 1]:
                        dp[j + 1] = dp[j]
                prev_diag = tmp
        lcs_hit += dp[lb]
        if la == lb and lb >= 2:
            sa, sb = sorted(a), sorted(b)
            sx = sum(sa); sy = sum(sb)
            xx = sum(v * v for v in sa); yy = sum(v * v for v in sb)
            xy = sum(u * v for u, v in zip(sa, sb))
            cov = lb * xy - sx * sy
            sc = (lb * xx - sx * sx) * (lb * yy - sy * sy)
            scorr_sum += (1.0 - min(1.0, abs(cov) / math.sqrt(sc))) if sc > 0 else 1.0
            scorr_n += 1.0
    denom = max(1.0, elem_tot)
    mg = gap_sum / float(n_rows)
    return np.array([
        mg / 9.0,
        exact_len / float(n_rows),
        mg / float(max(1, limit - depth + 1)),
        pref_mm / denom,
        suff_mm / denom,
        rev_mm / denom,
        ms_hit / denom,
        lcs_hit / denom,
        (scorr_sum / scorr_n) if scorr_n > 0 else 1.0,
        sign_ok / float(n_rows),
        par_ok / float(n_rows),
        sorted_both / float(n_rows),
        min(10.0, mag_diff / float(n_rows)) / 10.0,
        exact_row / float(n_rows),
        non_empty / float(n_rows),
        1.0,
    ], dtype=np.float64)


def train_guided_weights(seed: int = 40401, n_traj: int = 2400, max_depth: int = 25, steps: int = 160,
                         *, checkpoint=None, resume=False, checkpoint_every=10, stop_after=None):
    """Train the real guided bridge scorer; checkpoint mode uses one BLAS thread.

    The synthetic order is deterministic and regenerated before restoring Adam
    state. Full batches consume no random values after initialization.
    """
    if any(type(x) is not int for x in (seed,n_traj,max_depth,steps,checkpoint_every)) or min(n_traj,steps,checkpoint_every)<1 or max_depth<4:
        raise ValueError("invalid guided trainer configuration")
    if checkpoint is None:
        if resume or stop_after is not None:
            raise ValueError("checkpoint required")
        return _train_guided_weights(seed,n_traj,max_depth,steps,checkpoint=None,checkpoint_every=checkpoint_every)
    if stop_after is not None and (type(stop_after) is not int or not 0<=stop_after<steps):
        raise ValueError("invalid stop_after")
    checkpoint=Path(checkpoint)
    with checkpoint_lock(checkpoint), threadpool_limits(limits=1, user_api="blas"):
        if checkpoint.exists()!=bool(resume):
            raise ValueError("checkpoint existence does not match resume request")
        return _train_guided_weights(seed,n_traj,max_depth,steps,checkpoint=checkpoint,resume=resume,
                                     checkpoint_every=checkpoint_every,stop_after=stop_after)


def _train_guided_weights(seed, n_traj, max_depth, steps, *, checkpoint, resume=False,
                          checkpoint_every=10, stop_after=None):
    """Hindsight-relabel synthetic random DSL trajectories into a 2-layer ReLU MLP (16->32->1+24)."""
    rng = random.Random(seed)
    np_rng = np.random.default_rng(seed + 17)
    val_x, val_y = [], []
    pol_x, pol_op = [], []
    trajs = []
    for _ in range(n_traj):
        xs = [[rng.randint(-9, 9) for _ in range(rng.randint(5, 9))] for _ in range(5)]
        length = rng.randint(4, max_depth)
        states = [xs]
        ops = []
        cur = xs
        for _ in range(length):
            op = rng.randrange(24)
            nxt = [execute((op,), r) for r in cur]
            if any(r is None for r in nxt) or all(len(r) == 0 for r in nxt):
                break
            ops.append(op)
            states.append(nxt)
            cur = nxt
        if len(ops) < 3:
            continue
        trajs.append((states, ops))
    for i, (states, ops) in enumerate(trajs):
        L = len(ops)
        goal = states[-1]
        picks = sorted(set(rng.sample(range(L), min(6, L))))
        for t in picks:
            f = state_goal_features(states[t], goal, t, max_depth)
            val_x.append(f)
            val_y.append((L - t) / float(max_depth))
            pol_x.append(f)
            pol_op.append(ops[t])
        # Multi-subgoal hindsight relabeling: intermediate states as subgoals (teaches anchor matching!).
        if L >= 6:
            t_mid = rng.randrange(2, L - 1)
            t_sub = rng.randrange(0, t_mid)
            f_sub = state_goal_features(states[t_sub], states[t_mid], t_sub, max_depth)
            val_x.append(f_sub)
            val_y.append((t_mid - t_sub) / float(max_depth))
            pol_x.append(f_sub)
            pol_op.append(ops[t_sub])
        other_goal = trajs[(i + 1) % len(trajs)][0][-1]
        t_neg = rng.randrange(L)
        if all(len(a) >= len(b) for a, b in zip(states[t_neg], other_goal)):
            val_x.append(state_goal_features(states[t_neg], other_goal, t_neg, max_depth))
            val_y.append(1.5)

    vx = np.asarray(val_x, dtype=np.float64)
    vy = np.asarray(val_y, dtype=np.float64)
    px = np.asarray(pol_x, dtype=np.float64)
    py = np.asarray(pol_op, dtype=np.int64)

    if not len(vx) or not len(px):
        raise ValueError("no valid synthetic trajectories")

    # Joint 2-layer ReLU MLP (16 -> 32 -> 1 value + 24 policy logits) trained with Adam.
    w1 = np_rng.normal(0.0, 0.25, size=(32, 16))
    b1 = np.zeros(32, dtype=np.float64)
    wv = np_rng.normal(0.0, 0.15, size=(32,))
    bv = np.array(float(vy.mean()), dtype=np.float64)
    wp = np_rng.normal(0.0, 0.08, size=(24, 32))
    bp = np.zeros(24, dtype=np.float64)
    params = [w1, b1, wv, bv, wp, bp]
    ms = [np.zeros_like(p) for p in params]
    vs = [np.zeros_like(p) for p in params]
    lr = 0.025
    l2 = 2e-4
    nv = float(len(vx))
    np_n = float(len(px))

    start = 0
    if checkpoint is not None:
        ident = C.identity(seed,n_traj,max_depth,steps,(vx,vy,px,py),params)
        if resume:
            start, params, ms, vs = C.restore(checkpoint,ident,params)
            w1,b1,wv,bv,wp,bp = params
        else:
            C.save(checkpoint,ident,0,params,ms,vs)
        if stop_after is not None and stop_after <= start:
            if stop_after != start:
                raise ValueError("stop_after precedes durable cursor")
            raise TrainingInterrupted(start)

    for step in range(start+1, steps + 1):
        # Value head forward/backward
        zv = vx @ w1.T + b1
        hv = np.maximum(0.0, zv)
        pred_v = hv @ wv + bv
        dv = (2.0 / nv) * (pred_v - vy)
        gwv = hv.T @ dv + l2 * wv
        gbv = np.array(float(dv.sum()))
        dhv = np.outer(dv, wv) * (zv > 0.0)
        gw1 = dhv.T @ vx + l2 * w1
        gb1 = dhv.sum(axis=0)

        # Policy head forward/backward (0.25 weight)
        zp = px @ w1.T + b1
        hp = np.maximum(0.0, zp)
        logits = hp @ wp.T + bp
        logits -= logits.max(axis=1, keepdims=True)
        probs = np.exp(logits)
        probs /= probs.sum(axis=1, keepdims=True)
        probs[np.arange(len(py)), py] -= 1.0
        dp = (0.25 / np_n) * probs
        gwp = dp.T @ hp + l2 * wp
        gbp = dp.sum(axis=0)
        dhp = (dp @ wp) * (zp > 0.0)
        gw1 += dhp.T @ px
        gb1 += dhp.sum(axis=0)

        grads = [gw1, gb1, gwv, gbv, gwp, gbp]
        for idx, (p, g) in enumerate(zip(params, grads)):
            ms[idx] = 0.9 * ms[idx] + 0.1 * g
            vs[idx] = 0.999 * vs[idx] + 0.001 * (g * g)
            m_hat = ms[idx] / (1.0 - 0.9**step)
            v_hat = vs[idx] / (1.0 - 0.999**step)
            p -= lr * m_hat / (np.sqrt(v_hat) + 1e-8)

        if checkpoint is not None and (step % checkpoint_every == 0 or step == steps or step == stop_after):
            C.save(checkpoint, ident, step, params, ms, vs)
        if step == stop_after:
            raise TrainingInterrupted(step)

    return w1.tolist(), b1.tolist(), wv.tolist(), float(bv), wp.tolist(), bp.tolist()
