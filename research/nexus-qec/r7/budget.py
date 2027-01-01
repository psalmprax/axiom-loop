"""CPU-capped synthesis on fresh four-wire programs, including all policy setup."""
from collections import deque
import json
import random
from time import process_time_ns as now

IDENTITY = (1, 2, 4, 8)
EDGES = [(j, j+1) for j in range(3)] + [(j+1, j) for j in range(3)]


def move(state, pair):
    x = list(state)
    i,j = pair
    x[j] ^= x[i]
    return tuple(x)


def targets(seed):
    rng = random.Random(seed)
    tasks = {}
    while len(tasks) < 2048:
        rows = IDENTITY
        for edge in rng.choices(EDGES, k=rng.randrange(6,25)):
            rows = move(rows, edge)
        tasks[rows] = None
    return list(tasks)


def verify(rows, word):
    for x in range(16):
        out = x
        for i,j in word:
            if abs(i-j) != 1 or not 0 <= i < 4 or not 0 <= j < 4:
                raise ValueError("invalid edge")
            out ^= ((out >> i) & 1) << j
        expected = sum((((x & r).bit_count() & 1) << k) for k,r in enumerate(rows))
        if expected != out:
            raise ValueError("bad synthesis")


def trial(tasks, policy, budget_ms=100):
    start = now()
    deadline = start + budget_ms * 10**6
    learned = {IDENTITY: ()}
    pending = deque([IDENTITY])
    completed = cost = 0
    for target in tasks:
        if policy == "cold":
            learned = {IDENTITY: ()}
            pending = deque([IDENTITY])
        while pending and (policy == "eager" or target not in learned):
            if now() >= deadline:
                break
            key = pending.popleft()
            for edge in EDGES:
                out = move(key,edge)
                if out not in learned:
                    learned[out] = learned[key]+(edge,)
                    pending.append(out)
        if now() >= deadline:
            break
        word = learned[target]
        verify(target, word)
        if now() >= deadline:
            break
        completed += 1
        cost += len(word)
    return dict(policy=policy, verified=completed, total_cx=cost, cpu_ns=now()-start,
                deadline_ns=budget_ms*10**6, states=len(learned))


def experiment():
    rows = []
    order = ["cold", "incremental", "eager"]
    for seed in range(8100,8109):
        tasks = targets(seed)
        for policy in order:
            rows.append(dict(seed=seed, **trial(tasks, policy)))
        order = order[1:] + order[:1]
    return rows


if __name__ == "__main__":
    print(json.dumps(experiment(), indent=2))
