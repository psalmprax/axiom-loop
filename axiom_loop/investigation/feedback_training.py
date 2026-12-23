"""CPU training on private-to-training traces. Held-out judges never enter this module."""
from time import perf_counter
import numpy as np
from .feedback_search import Rank, actions, apply, beam, state_features
from .predictive_queries import pretrain, softmax
from ..research.verify import execute


def traces(tasks):
    """Predict a future embedding. Use alternative successors even off the source path."""
    inputs, targets, groups = [], [], []
    for xs, program in tasks:
        rows = tuple(map(tuple, xs))
        states = [rows]
        for op in program:
            states.append(apply(states[-1], op))
        for d, parent in enumerate(states[:-1], 1):
            start = len(inputs)
            positive = []
            for op, nxt, desc in actions(parent, states[-1], d, len(program)):
                future = nxt
                for a in program[d:d+2]:
                    future = apply(future, a)
                    if future is None:
                        break
                if future is None:
                    continue
                inputs.append(desc)
                targets.append(state_features(future))
                positive.append(nxt == states[d])
            groups.append((slice(start, len(inputs)), np.asarray(positive)))
    return np.asarray(inputs), np.asarray(targets), groups


def imitate(model, groups, rate=.05):
    for x, good in groups:
        z = model.features(x)
        p = softmax(z @ model.weights)
        model.weights += rate*((good/good.sum()-p) @ z)


def successors(model, tasks, width):
    """Collect actual beam competitors. Verify suffix completions on training rows.

    Score fractional agreement as a process reward. Complete matches supply
    supervised positives. The extra rows are unavailable to beam ranking.
    """
    for xs, program, private in tasks:
        goal = [execute(program, q) for q in xs]
        check = list(xs)+list(private)
        wanted = [execute(program, q) for q in check]
        if None in wanted:
            raise ValueError('undefined training target')
        groups = []
        def visit(level, pool, x, selected):
            # Score both retained and rejected states, balancing these strata.
            indices = list(selected)
            selected_set = set(indices)
            indices.extend([i for i in range(len(pool)) if i not in selected_set][:width])
            reward = []
            for i in indices:
                full = pool[i][0]+tuple(program[level:])
                matches = sum(execute(full, q) == y for q, y in zip(check, wanted))
                reward.append(.5*(matches == len(check))+.5*matches/len(check))
            groups.append((x[indices], np.asarray(reward)))
        beam(xs, goal, model=model, depth=len(program), width=width, visit=visit)
        yield from groups


def train(tasks, seed, *, width=6, samples=8):
    if samples < 2:
        raise ValueError('need two trajectories for leave-one-out')
    tasks = list(tasks)
    if not tasks:
        raise ValueError('empty training tasks')
    begin = perf_counter()
    x, y, labels = traces([(xs, p) for xs, p, _ in tasks])
    models = {}
    for kind in ('shuffled', 'pre'):
        enc = pretrain(x, y, seed, shuffle=kind == 'shuffled', epochs=8)
        model = Rank(enc, np.zeros(x.shape[1]+enc.projection.shape[1]))
        imitate(model, [(x[s], p) for s, p in labels])
        models[kind] = model
    start = perf_counter()
    groups = list(successors(model, tasks, width))
    supervised = [(x, r == 1) for x, r in groups if np.any(r == 1)]
    post = Rank(model.predictor, model.weights.copy())
    imitate(post, supervised)
    models['post'] = post
    start2 = perf_counter()
    continued = Rank(post.predictor, post.weights.copy())
    # Same collected groups. Skip flat rewards. Timings and update counts can differ.
    imitate(continued, [(x, r == r.max()) for x, r in groups if np.ptp(r) > 0])
    models['continued'] = continued
    start3 = perf_counter()
    rl = Rank(post.predictor, post.weights.copy())
    mixed = 0
    rng = np.random.default_rng(seed)
    for x, reward in groups:
        z = rl.features(x)
        p = softmax(z @ rl.weights)
        picks = rng.choice(len(p), size=samples, p=p)
        r = reward[picks]
        if np.ptp(r) == 0:
            continue
        mixed += 1
        advantage = (samples*r-r.sum())/(samples-1)
        grad = advantage @ (z[picks]-p@z)/samples
        rl.weights += .08*grad/max(1., np.linalg.norm(grad))
    models['rl'] = rl
    return models, dict(trace_rows=len(y), groups=len(groups), verified_groups=len(supervised),
                        mixed=mixed, samples=samples*len(groups),
                        pre_seconds=start-begin, post_and_collection_seconds=start2-start,
                        continued_seconds=start3-start2, rl_seconds=perf_counter()-start3)


def timed_update(post, groups, kind, seconds, seed, samples=8):
    """Compare final updates over the same cached, training-only process rewards.

    Each group is a contextual bandit. GRPO uses two clipped steps on one
    sampled group. The reward distribution is fixed by suffix completion.
    CPU time includes sampling and all updates, excluding shared collection.
    """
    from time import process_time
    if (kind not in ('supervised', 'rloo', 'group') or not groups or samples < 2
            or not np.isfinite(seconds) or not 0 < seconds <= 3600):
        raise ValueError('invalid comparison')
    rng = np.random.default_rng(seed)
    policy = Rank(post.predictor, post.weights.copy())
    visited = informative = draws = iterations = 0
    start = process_time()
    while process_time()-start < seconds:
        x, reward = groups[visited % len(groups)]
        visited += 1
        z = policy.features(x)
        p = softmax(z @ policy.weights)
        if kind == 'supervised':
            if np.ptp(reward) == 0:
                continue
            best = reward == reward.max()
            grad = (best/best.sum()-p) @ z
            policy.weights += .02*grad/max(1., np.linalg.norm(grad))
            informative += 1
            iterations += 1
            continue
        idx = rng.choice(len(p), p=p, size=samples)
        draws += samples
        r = reward[idx]
        if np.ptp(r) == 0:
            continue
        informative += 1
        if kind == 'rloo':
            advantage = (samples*r-r.sum())/(samples-1)
        else:
            advantage = (r-r.mean())/max(r.std(), 1e-8)
        for _ in range(2 if kind == 'group' else 1):
            current = softmax(z @ policy.weights)
            ratio = current[idx]/p[idx]
            active = np.where(advantage >= 0, ratio <= 1.2, ratio >= .8)
            grad = (active*ratio*advantage) @ (z[idx]-current@z)/samples
            policy.weights += .02*grad/max(1., np.linalg.norm(grad))
            iterations += 1
    return policy, dict(cpu_seconds=process_time()-start, groups=visited, mixed=informative,
                        sampled=draws, updates=iterations)
