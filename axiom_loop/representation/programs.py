"""Equivalent programs (workstreams W02, W10 and W16).

Polynomial programs are compared exactly: two functions are the same if their canonical
polynomials are, and a certificate of that can be rechecked by a second implementation.
List programs are compared by their outputs on the task at hand, which is all a search
needs: two partial programs that have produced the same lists can be extended in the same
ways, so only the first one has to be kept. `enumerate_task` measures how many candidates
that saves at identical results, and `landscape` describes the search space before and
after merging equivalent programs. Equal outputs on a task's inputs justify the merge for
that task only: `agree` reports such agreement at the level "examples", not "proved".
"""
import ast
import inspect
import textwrap

import sympy as sp

from . import graphs
from .verdict import Verdict


def from_source(program):
    """The arithmetic graph of `def f(args): return <polynomial expression>`, and its argument names."""
    source = program if isinstance(program, str) else inspect.getsource(program)
    tree = ast.parse(textwrap.dedent(source))
    if len(tree.body) != 1 or not isinstance(tree.body[0], ast.FunctionDef):
        raise ValueError("expected one function")
    function = tree.body[0]
    if len(function.body) != 1 or not isinstance(function.body[0], ast.Return):
        raise ValueError("expected a single return statement")
    arguments = [a.arg for a in function.args.args]

    def build(node):
        if isinstance(node, ast.Name) and node.id in arguments:
            return graphs.var(node.id)
        if isinstance(node, ast.Constant) and type(node.value) is int:
            return graphs.const(node.value)
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
            return graphs.sub(graphs.const(0), build(node.operand))
        if isinstance(node, ast.BinOp):
            if isinstance(node.op, ast.Pow):
                if not (isinstance(node.right, ast.Constant) and type(node.right.value) is int):
                    raise ValueError("only whole-number powers")
                return graphs.power(build(node.left), node.right.value)
            ops = {ast.Add: graphs.add, ast.Sub: graphs.sub, ast.Mult: graphs.mul}
            if type(node.op) in ops:
                return ops[type(node.op)](build(node.left), build(node.right))
        raise ValueError(f"not a polynomial program: {ast.dump(node)[:60]}")

    return build(function.body[0].value), arguments


def same(a, b) -> Verdict:
    """Are two polynomial programs the same function of their arguments, in order?"""
    (ga, args_a), (gb, args_b) = from_source(a), from_source(b)
    if len(args_a) != len(args_b):
        return Verdict("refuted", "different numbers of arguments")
    if args_a != args_b:
        gb, _ = from_source(_renamed(b, dict(zip(args_b, args_a))))
    return graphs.equivalent(ga, gb)


def _renamed(program, mapping):
    source = program if isinstance(program, str) else inspect.getsource(program)
    tree = ast.parse(textwrap.dedent(source))
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and node.id in mapping:
            node.id = mapping[node.id]
        if isinstance(node, ast.arg) and node.arg in mapping:
            node.arg = mapping[node.arg]
    return ast.unparse(tree)


def classes(programs):
    """Group polynomial programs that compute the same function. Returns lists of indices."""
    groups = {}
    for index, program in enumerate(programs):
        graph, arguments = from_source(program)
        order = {name: f"_{i}" for i, name in enumerate(arguments)}
        form = frozenset((tuple(sorted((order[v], e) for v, e in monomial)), value)
                         for monomial, value in graphs.polynomial(graph).items())
        groups.setdefault((len(arguments), form), []).append(index)
    return list(groups.values())


def certificate(a, b):
    """A claim of equality together with the normal form it rests on."""
    verdict = same(a, b)
    if verdict.status != "proved":
        return None
    graph, arguments = from_source(a)
    form = sorted((str(monomial), str(value)) for monomial, value in graphs.polynomial(graph).items())
    return dict(claim="the two programs are the same polynomial", arguments=arguments, normal_form=form)


def check_certificate(cert, a, b) -> Verdict:
    """Recheck with a second implementation: sympy expands the difference of the two sources."""
    graph, _ = from_source(a)            # both sources must be polynomial programs before anything evaluates them
    from_source(b)

    def expression(program, names):
        source = program if isinstance(program, str) else inspect.getsource(program)
        function = ast.parse(textwrap.dedent(source)).body[0]
        own = [arg.arg for arg in function.args.args]
        symbols = {name: sp.Symbol(shared) for name, shared in zip(own, names)}
        return sp.sympify(ast.unparse(function.body[0].value), locals=symbols)

    left, right = expression(a, cert["arguments"]), expression(b, cert["arguments"])
    if sp.expand(left - right) != 0:
        return Verdict("refuted", "sympy finds a nonzero difference", witness=sp.expand(left - right))
    form = sorted((str(m), str(v)) for m, v in graphs.polynomial(graph).items())
    if form != cert["normal_form"]:
        return Verdict("refuted", "the certificate's normal form is not that of the program")
    return Verdict("proved", "two implementations agree: canonical expansion and sympy's expansion of the difference")


# -- list programs ---------------------------------------------------------------------------------------------
def _dsl():
    from ..domains import nnps
    return nnps._import()[0], nnps.END


def agree(program_a, program_b, inputs) -> Verdict:
    """Do two list programs give the same outputs on these inputs?

    Agreement on a finite set of inputs is evidence, never proof, and the verdict says so."""
    dsl, _ = _dsl()
    inputs = [list(x) for x in inputs]
    for x in inputs:
        if dsl.run(list(program_a), list(x)) != dsl.run(list(program_b), list(x)):
            return Verdict("refuted", "the two programs differ on an input", witness=x)
    return Verdict("examples", f"equal outputs on {len(inputs)} inputs; this does not prove the programs equal")


def enumerate_task(task, max_len=3, prune=True):
    """Shortest-first search for a program matching the task's examples.

    Returns (program or None, candidates evaluated). With pruning, a candidate whose outputs on
    the task's inputs were already produced by an earlier program is not extended. The search
    order is the same in both modes, so the program found is the same one."""
    dsl, ops = _dsl()
    goal = tuple(map(tuple, task["outs"]))
    start = tuple(map(tuple, task["ins"]))
    seen = {start}
    level, evaluated = [((), start)], 0
    for _ in range(max_len):
        grown = []
        for program, state in level:
            for op in range(ops):
                evaluated += 1
                after = []
                for row in state:
                    out = dsl.run([op], list(row))
                    if out is None:
                        break
                    after.append(tuple(out))
                else:
                    after = tuple(after)
                    candidate = (*program, op)
                    if after == goal:
                        return list(candidate), evaluated
                    if prune:
                        if after in seen:
                            continue
                        seen.add(after)
                    grown.append((candidate, after))
        level = grown
    return None, evaluated


def pruning_benchmark(seed=0, tasks=150, max_len=3):
    """Candidates evaluated with and without merging equivalent programs, at identical results."""
    from ..domains import nnps
    plain = merged = solved = same_program = 0
    for task in nnps.make_tasks(seed, tasks):
        a, count_a = enumerate_task(task, max_len, prune=False)
        b, count_b = enumerate_task(task, max_len, prune=True)
        plain, merged = plain + count_a, merged + count_b
        solved += a is not None
        same_program += a == b
    return dict(tasks=tasks, max_len=max_len, solved=solved, identical_results=same_program,
                evaluated_plain=plain, evaluated_merged=merged, reduction=1 - merged / plain)


def landscape(task, max_len=2, length_weight=0.0):
    """The search space of one task before and after merging programs with equal outputs.

    A program's cost is the number of examples it gets wrong plus `length_weight` per operation.
    A trap is a program that is wrong and has no single edit (substitute, delete or insert one
    operation) that does better. Without a weight on length most traps are plateaus, where
    every neighbour is equally wrong; with one, only real local minima remain."""
    dsl, ops = _dsl()
    goal = [list(o) for o in task["outs"]]

    def cost_and_state(program):
        outs = [dsl.run(list(program), list(x)) for x in task["ins"]]
        return sum(o != g for o, g in zip(outs, goal)), repr(outs)

    programs = [()]
    for _ in range(max_len):
        programs += [(*p, op) for p in programs if len(p) == len(programs[-1]) for op in range(ops)]
    info = {p: cost_and_state(p) for p in programs}

    def neighbours(p):
        for i in range(len(p)):
            yield p[:i] + p[i + 1:]
            for op in range(ops):
                if op != p[i]:
                    yield p[:i] + (op,) + p[i + 1:]
        if len(p) < max_len:
            for i in range(len(p) + 1):
                for op in range(ops):
                    yield p[:i] + (op,) + p[i:]

    def cost(p):
        return info[p][0] + length_weight * len(p)

    traps = [p for p in programs if info[p][0] > 0 and all(cost(q) >= cost(p) for q in neighbours(p))]
    solutions = {p for p in programs if info[p][0] == 0}
    regions, unvisited = [], set(solutions)
    while unvisited:                                     # solutions joined by single edits form one region
        region, frontier = set(), [unvisited.pop()]
        while frontier:
            current = frontier.pop()
            region.add(current)
            for q in neighbours(current):
                if q in unvisited:
                    unvisited.discard(q)
                    frontier.append(q)
        regions.append(region)
    return dict(programs=len(programs), behaviours=len({s for _, s in info.values()}),
                solutions=len(solutions), solution_behaviours=len({info[p][1] for p in solutions}),
                solution_regions=len(regions), largest_region=max(map(len, regions), default=0),
                traps=len(traps), trap_behaviours=len({info[p][1] for p in traps}))
