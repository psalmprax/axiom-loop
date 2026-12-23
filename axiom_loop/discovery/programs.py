"""Hierarchical synthesis. Only the optional counterexample teacher gets a source oracle."""
from pathlib import Path
import random
import subprocess

from ..core import digest, IntegrityError
from ..domains import nnps
from ..research import verify
from ..synthesis.evolve import expand, encode


def build(path, *, prune_conflicts=False, research=False, trace=False):
    here = Path(__file__).parent
    original = (here.parent / "deep/frontier.cpp").read_text()
    if original.count("\nint main()") != 1:
        raise IntegrityError("changed frontier entry point")
    unit = original.split("\nint main()")[0] + (here / "hierarchy.cpp").read_text()
    options = ["-DAXIOM_PRUNE_CONFLICTS"] if prune_conflicts else []
    if trace:
        options.append("-DAXIOM_TRACE")
    if research or trace:
        options.extend(["-DAXIOM_STATE_STUDY", "-I", str(here.parent / "investigation")])
    subprocess.run(["c++", *options, "-std=c++17", "-Wall", "-Wextra", "-Werror", "-O3",
                    "-x", "c++", "-", "-o", str(path)], text=True, input=unit, timeout=90, check=True)
    return path.resolve()


def checked(p, examples, limit):
    if not p or len(p) > limit or any(type(k) is not int or k not in range(nnps.END) for k in p):
        return False
    return all(nnps.verify(t, p) and all(verify.execute(p, x) == y
               for x, y in zip(t["ins"], t["outs"], strict=True)) for t in examples)


def search(binary, examples, operators, limit=25, budget=600000, width=512, mode=0, order=None, guidance=None):
    if not 1 <= len(examples) <= 17 or len(operators) > 128:
        raise ValueError("invalid batch")
    macros = [expand(operators, [i+nnps.END]) for i in range(len(operators))]
    args = [limit, width, budget, mode, len(macros), len(examples)-1]
    args.extend("".join(chr(97+k) for k in unit) for unit in macros)
    for t in examples:
        for name in ("ins", "outs"):
            if len(t[name]) != 5:
                raise ValueError("expected five pairs")
            for seq in t[name]:
                if len(seq) > 12 or any(type(v) is not int or abs(v) > 10**9 for v in seq):
                    raise ValueError("invalid value")
                args.extend((len(seq), *seq))
    if order is not None:
        if any(type(k) is not int for k in order) or sorted(order) != list(range(nnps.END)):
            raise ValueError("expected a permutation of all primitives")
        args.append("".join(chr(97+k) for k in order))
    if guidance is not None:
        if (order is not None or len(guidance) != 101 or type(guidance[0]) is not int
                or guidance[0] not in range(3) or any(not 0 <= x <= 1 for x in guidance[1:])):
            raise ValueError("invalid study configuration")
        args.extend(guidance)
    response = subprocess.run([str(binary)], input=" ".join(map(str, args))+"\n",
                              text=True, timeout=60, capture_output=True, check=True)
    steps, joins, rejected, cut, *p = map(int, response.stdout.split())
    if not (0 <= steps <= budget and 0 <= rejected <= joins and 0 <= cut <= len(p)):
        raise IntegrityError("wrong native counters")
    if p and not checked(p, examples, limit):
        raise IntegrityError("candidate failed independent replay")
    return p or None, dict(steps=steps, joins=joins, rejected=rejected, cut=cut, mode=mode)


def certificate(p, examples, operators):
    """Infer reusable subprogram boundaries and persist all intermediate-state digests."""
    code = encode(operators, p)
    def visit(ids, inputs):
        if len(ids) == 1:
            block = expand(operators, ids)
            after = [verify.execute(block, x) for x in inputs]
            return dict(op=ids[0], state=digest(after)), after
        n = len(ids)//2
        a, middle = visit(ids[:n], inputs)
        b, after = visit(ids[n:], middle)
        return dict(left=a, right=b, state=digest(after)), after
    root, ys = visit(code, [x for t in examples for x in t["ins"]])
    if ys != [y for t in examples for y in t["outs"]]:
        raise IntegrityError("invalid program proof")
    return root


def teach(oracle, candidate, rng, probes=64):
    """Find a counterexample among fresh probes. None of the audit inputs are supplied."""
    dsl, _ = nnps._import()
    mismatches, other = [], []
    for x in dsl.sample_inputs(rng, n_ex=probes):
        y = oracle(x)
        if y is None:
            continue
        (mismatches if verify.execute(candidate, x) != y else other).append((x, y))
    batch = (mismatches + other)[:5]
    if not mismatches or len(batch) < 5:
        return None
    return {"ins": [x for x, _ in batch], "outs": [y for _, y in batch]}


def solve(binary, task, operators, limit=25, prior=None, oracle=None, seed=0, rounds=2, budget=600000, order=None):
    if limit not in range(1, 101) or not 0 <= rounds <= 16 or not 100 <= budget <= 6000000:
        raise ValueError("outside supported limits")
    example = {k: task[k] for k in ("ins", "outs")}
    tests = [example]
    if prior and not checked(prior, tests, limit):
        raise IntegrityError("prior does not fit")
    rng = random.Random(seed)
    answer = prior
    work = []
    queries = 0
    passive = None
    failures = []
    for iteration in range(1+(rounds if oracle else 0)):
        if not answer:
            for mode in ((2, 0, 1) if iteration else (0, 1, 2)):
                answer, report = search(binary, tests, operators, limit, budget, mode=mode, order=order)
                work.append(report)
                if answer:
                    break
        if not answer:
            failures.append("budget_exhausted")
            break
        if iteration == 0:
            passive = answer
        if not oracle or iteration == rounds:
            break
        queries += 64
        extra = teach(oracle, answer, rng)
        if extra is None:
            break
        tests.append(extra)
        failures.append("counterexample")
        answer = None
    proof = certificate(answer, tests, operators) if answer else None
    return dict(passive=passive, answer=answer, queries=queries, teaching=tests[1:], work=work,
                proof=proof, failures=failures)


def long_task(rng, length):
    """Construct longer tasks by rejecting a destructive prefix before extending it."""
    if not 25 <= length <= 100:
        raise ValueError("unsupported planted length")
    dsl, _ = nnps._import()
    for _ in range(200):
        xs = dsl.sample_inputs(rng)
        ys = xs
        program = []
        for _ in range(length):
            choices = list(range(nnps.END))
            rng.shuffle(choices)
            for op in choices:
                proposed = [dsl.run([op], y) for y in ys]
                if proposed != ys and nnps.nondegenerate(xs, proposed):
                    program.append(op)
                    ys = proposed
                    break
            else:
                break
        if len(program) == length:
            gx = dsl.sample_inputs(rng)
            return dict(ins=xs, outs=ys, hidden=dict(prog=program, gen_ins=gx,
                                                     gen_outs=[dsl.run(program, x) for x in gx]))
    raise RuntimeError("no valid long program")
