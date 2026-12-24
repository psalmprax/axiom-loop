"""Matched-diversity 1-query stress benchmark where longest/diverse tie on all 12 queries."""
from collections import Counter, defaultdict
import json
import random
from time import perf_counter
import numpy as np
import dsl
from axiom_loop.investigation.predictive_queries import observation
from axiom_loop.investigation.query_value import Ranker, features, fit_latent, rich_features, ranked_probe
from axiom_loop.research.verify import execute


def _checked(p, x):
    res = execute(p, x)
    if res != dsl.run(p, x):
        raise ArithmeticError("interpreter mismatch")
    return None if res is None else tuple(res)


def _matched_menu(rng):
    """12 distinct queries, EVERY query has exact len(q) == 6 and len(set(q)) == 4."""
    def pick4(pool):
        vals = rng.sample(pool, 4)
        extra = [rng.choice(vals), rng.choice(vals)]
        arr = vals + extra
        rng.shuffle(arr)
        return arr

    builders = [
        lambda: pick4([1, 2, 3, 4, 5, 6, 7, 8]),                     # all positive
        lambda: pick4([-8, -7, -6, -5, -4, -3, -2, -1]),             # all negative
        lambda: pick4([-6, -4, -2, 0, 2, 4, 6, 8]),                  # all even
        lambda: pick4([-7, -5, -3, -1, 1, 3, 5, 7]),                 # all odd
        lambda: sorted(pick4([-5, -3, -1, 0, 1, 3, 5, 7])),          # ascending sorted
        lambda: sorted(pick4([-5, -3, -1, 0, 1, 3, 5, 7]), reverse=True),  # descending
        lambda: (lambda v: [0, 1, -1, v[0], v[1], v[2]])(rng.choices([-2, 2, 3, -3, 4], k=3)),  # has 0,1,-1 (checked below)
        lambda: pick4([-9, -7, -5, -4, 4, 5, 7, 9]),                 # large |x| > 2
        lambda: (lambda v: [v[0], v[1], v[2], v[3], v[3], v[3]])(rng.sample([-5, -2, 1, 4, 7], 4)),  # unique prefix
        lambda: (lambda v: [v[0], v[0], v[0], v[1], v[2], v[3]])(rng.sample([-5, -2, 1, 4, 7], 4)),  # unique suffix
        lambda: (lambda p, n: [p[0], n[0], p[1], n[1], p[0], n[1]])(rng.sample([1, 2, 3, 4, 5], 2), rng.sample([-5, -4, -3, -2, -1], 2)),  # alt sign
        lambda: pick4([-8, -3, -1, 0, 2, 5, 8]),                     # wide mixed
    ]
    menu = []
    for b in builders:
        for _ in range(40):
            q = b()
            if len(q) == 6 and len(set(q)) == 4 and q not in menu:
                menu.append(q)
                break
        else:
            while True:
                q = pick4(list(range(-8, 9)))
                if q not in menu:
                    menu.append(q)
                    break
    rng.shuffle(menu)
    return menu


def generate_hard_dataset(seed, length, count):
    """Generate semantically distinct 8-program beams agreeing on visible examples + matched-diversity menus."""
    rng = random.Random(seed)
    visible = [[0, 1], [1, 0]]
    probe_sem = [[-3, 2, 0, 4], [5, -1, -4, 2, 1], [2, 2, -2, 0, 3], [-5, -3, -1, 2]]
    groups = defaultdict(list)
    seen_sem = defaultdict(set)
    for index in rng.sample(range(24**length), min(36000, 24**length)):
        p = tuple((index // (24**j)) % 24 for j in range(length))
        key = tuple(_checked(p, x) for x in visible)
        if None in key:
            continue
        sem = tuple(_checked(p, x) for x in probe_sem)
        if None in sem or sem in seen_sem[key]:
            continue
        seen_sem[key].add(sem)
        groups[key].append(p)
    eligible = [g for g in groups.values() if len(g) >= 8]
    rng.shuffle(eligible)
    tasks = []
    judge_rng = random.Random(seed + 999999)
    for g in eligible:
        for _ in range(max(2, len(g) // 2)):
            beam = rng.sample(g, 8)
            menu = _matched_menu(rng)
            judge = [[judge_rng.randint(-8, 8) for _ in range(judge_rng.randint(2, 8))] for _ in range(24)]
            ans = [[_checked(p, q) for p in beam] for q in menu]
            truth = [[_checked(p, q) for q in judge] for p in beam]
            if any(None in a for a in ans + truth):
                continue
            # Require genuine discrimination choice across queries.
            splits = [len(set(a)) for a in ans]
            if max(splits) == min(splits):
                continue
            tasks.append((beam, menu, ans, truth))
            if len(tasks) >= count:
                return tasks
    if len(tasks) < count:
        raise ValueError(f"insufficient hard tasks: {len(tasks)} < {count}")
    return tasks


def _eval_one_query(tasks, chooser):
    """Exact 1-query identification accuracy across all 8 uniform sources per menu."""
    per_menu = []
    for beam, menu, ans, truth in tasks:
        j = chooser(beam, menu, ans)
        col = ans[j]
        hits = 0
        for src in range(8):
            pick = col.index(col[src])
            hits += int(truth[pick] == truth[src])
        per_menu.append(hits)
    arr = np.array(per_menu, dtype=float)
    return arr


def _paired_ci(a, b, seed=2026):
    d = (a - b) / 8.0
    rng = np.random.default_rng(seed)
    idx = rng.integers(len(d), size=(3000, len(d)))
    means = d[idx].mean(axis=1)
    return dict(mean=float(d.mean()), ci95=[float(np.quantile(means, 0.025)), float(np.quantile(means, 0.975))])


def run():
    t0 = perf_counter()
    train_tasks = generate_hard_dataset(91001, 3, 1200)
    x_old = np.array([features(b, m) for b, m, _, _ in train_tasks])
    x_rich = np.array([rich_features(b, m) for b, m, _, _ in train_tasks])
    views = np.array([[observation([list(v) for v in a]) for a in ans] for _, _, ans, _ in train_tasks])
    rew = np.array([
        [sum(int(truth[a.index(a[s])] == truth[s]) for s in range(8)) / 8.0 for a in ans]
        for _, _, ans, truth in train_tasks
    ])
    old_lat = fit_latent(x_old, views, rew, rank=6, reg=20.0).deploy()
    rich_lat = fit_latent(x_rich, views, rew, rank=10, reg=40.0, feature_fn=rich_features).deploy()
    perm_lat = fit_latent(x_rich, views, rew, rank=10, reg=40.0, shuffle_seed=1993, feature_fn=rich_features).deploy()
    train_s = perf_counter() - t0

    # Held-out disjoint length 4 across 3 seeds = 960 menus * 8 sources = 7,680 episodes.
    test_tasks = []
    for s in (92501, 92502, 92503):
        test_tasks.extend(generate_hard_dataset(s, 4, 320))

    # Verify matched-diversity invariant: every query in every menu has len==6 and unique==4.
    assert all(len(q) == 6 and len(set(q)) == 4 for _, m, _, _ in test_tasks for q in m)

    arms = {
        "rich_latent": lambda b, m, a: rich_lat.choose(b, m),
        "old_latent": lambda b, m, a: old_lat.choose(b, m),
        "permuted": lambda b, m, a: perm_lat.choose(b, m),
        "diverse": lambda b, m, a: max(range(len(m)), key=lambda i: (len(set(m[i])), len(m[i]))),
        "longest": lambda b, m, a: max(range(len(m)), key=lambda i: (len(m[i]), len(set(m[i])))),
        "balanced": lambda b, m, a: max(range(len(m)), key=lambda i: (len({(int(v > 0) - int(v < 0), v % 2) for v in m[i]}), len(set(m[i])), len(m[i]))),
        "oracle_1step": lambda b, m, a: max(range(len(m)), key=lambda i: len(set(a[i]))),
    }
    res = {k: _eval_one_query(test_tasks, fn) for k, fn in arms.items()}
    # One source label throughout. Charge all public candidate evaluations
    # separately, even though all eight sources share the same first action.
    costs = {}
    for name, policy in (("rich", rich_lat), ("old", old_lat), ("fixed", Ranker(np.zeros(338)))):
        for budget in (1, 4, 12):
            key = f"{name}_probe_{budget}"
            executions = []
            def choose(beam, menu, _unused):
                j, _, work, _ = ranked_probe(beam, menu, policy, max_probes=budget)
                executions.append(work)
                return j
            res[key] = _eval_one_query(test_tasks, choose)
            costs[key] = dict(mean=float(np.mean(executions)), maximum=max(executions))
        baseline = "longest" if name=="fixed" else name+"_latent"
        if not np.array_equal(res[name+"_probe_1"], res[baseline]):
            raise ArithmeticError("one-probe regression")
        if not np.array_equal(res[name+"_probe_12"], res["oracle_1step"]):
            raise ArithmeticError("exhaustive probe disagreement")
    total = len(test_tasks) * 8
    summary = {k: dict(correct=int(v.sum()), total=total, rate=round(float(v.sum() / total), 5)) for k, v in res.items()}
    paired = {
        f"rich_latent_vs_{other}": _paired_ci(res["rich_latent"], res[other])
        for other in ("diverse", "longest", "balanced", "permuted", "old_latent")
    }
    for other in ("rich_probe_1", "old_probe_4", "fixed_probe_4", "rich_probe_12"):
        paired["rich_probe_4_vs_"+other] = _paired_ci(res["rich_probe_4"],res[other])
    return dict(train_menus=len(train_tasks), test_menus=len(test_tasks), episodes=total,
                train_seconds=round(train_s, 3), summary=summary, paired=paired,
                first_action_candidate_executions=costs)


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
