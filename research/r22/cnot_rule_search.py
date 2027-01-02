"""Five rounds of learned local CNOT rewrites on three wires.
Equal candidates per round. CPU accounting includes search, training,
verification and evaluation. No general self-improvement claim.
"""
import itertools
import json
import random
import time

GATES = list(itertools.permutations(range(3), 2))


def circuit(seed):
    rng = random.Random(seed)
    return tuple(rng.randrange(6) for _ in range(48))


def signature(seq):
    rows = [1, 2, 4]
    for gate in seq:
        a, b = GATES[gate]
        rows[b] ^= rows[a]
    return tuple(rows)


def replay(seq):
    outputs = []
    for value in range(8):
        for gate in seq:
            a, b = GATES[gate]
            if value & (1 << a):
                value ^= 1 << b
        outputs.append(value)
    return outputs


def reduce_word(seq, rules):
    stack = []
    for g in seq:
        stack.append(g)
        while True:
            if len(stack) >= 2 and stack[-1] == stack[-2]:
                del stack[-2:]
            elif len(stack) >= 3 and tuple(stack[-3:]) in rules:
                stack[-3:] = rules[tuple(stack[-3:])]
            else:
                break
    return tuple(stack)


def run():
    start = time.process_time()
    best = {}
    for size in range(3):
        for word in itertools.product(range(6), repeat=size):
            best.setdefault(signature(word), word)
    options = {}
    for word in itertools.product(range(6), repeat=3):
        if len(reduce_word(word, {})) == 3 and signature(word) in best:
            replacement = best[signature(word)]
            if replay(word) != replay(replacement):
                raise ArithmeticError("invalid candidate")
            options[word] = replacement
    train = [circuit(i) for i in range(64)]
    holdout = [circuit(i) for i in range(1000, 1256)]
    rules = {}
    history = []
    count = min(16, len(options) - 4)
    if count <= 0:
        raise ValueError("insufficient rules")
    for step in range(6):
        if step:
            candidates = random.Random(700+step).sample(sorted(options), count)
            def score(word):
                proposed = {**rules, word: options[word]}
                return sum(len(reduce_word(x, proposed)) for x in train), word
            selected = min(candidates, key=score)
            rules[selected] = options.pop(selected)
        outputs = [reduce_word(x, rules) for x in holdout]
        if any(replay(x) != replay(y) for x, y in zip(holdout, outputs)):
            raise ArithmeticError("compiler regression")
        history.append(dict(round=step, gates=sum(map(len, outputs)),
                            rules=list(rules.items()), cpu=time.process_time()-start))
    # Stronger domain-specific control, breadth-first synthesis of all
    # reachable transformations. Its cost scales badly with wire count.
    exact = {signature(()): ()}
    queue = [()]
    for word in queue:
        for gate in range(6):
            nxt = word + (gate,)
            key = signature(nxt)
            if key not in exact:
                exact[key] = nxt
                queue.append(nxt)
    controls = {}
    for name, compiled in [
        ("all_rules", [reduce_word(x, {**rules, **options}) for x in holdout]),
        ("shortest", [exact[signature(x)] for x in holdout]),
    ]:
        if any(replay(x) != replay(y) for x, y in zip(holdout, compiled)):
            raise ArithmeticError("control regression")
        controls[name] = sum(map(len, compiled))
    return dict(candidates=count, history=history, controls=controls,
                total_cpu=time.process_time()-start)


if __name__ == "__main__":
    print(json.dumps(run()))
