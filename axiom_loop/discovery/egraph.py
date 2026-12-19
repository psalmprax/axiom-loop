"""Bounded equality saturation over the positive MAG grammar."""
from collections import Counter
from itertools import product

from ..core import IntegrityError
from ..domains import maggrav as mag
from .algebra import fraction, multiply


def equivalent(a, b):
    x, y = fraction(a)
    u, v = fraction(b)
    return multiply(x, v) == multiply(y, u)


class Graph:
    """Hash-consed e-nodes with union-find, congruence closure and cost extraction."""
    def __init__(self, budget=1024):
        if not 4 <= budget <= 10000:
            raise ValueError("invalid graph limit")
        self.budget = budget
        self.parent = []
        self.table = {}
        self.edges = []
        self.steps = Counter()

    def find(self, i):
        while self.parent[i] != i:
            self.parent[i] = self.parent[self.parent[i]]
            i = self.parent[i]
        return i

    def add(self, op, *args):
        edge = (op, *(self.find(x) for x in args))
        if edge in self.table:
            return self.find(self.table[edge])
        if len(self.edges) >= self.budget:
            raise OverflowError("e-node limit")
        i = len(self.edges)
        self.edges.append(edge)
        self.parent.append(i)
        self.table[edge] = i
        return i

    def insert(self, tree):
        if isinstance(tree, str):
            return self.add(tree)
        return self.add(tree[0], self.insert(tree[1]), self.insert(tree[2]))

    def merge(self, x, y, rule):
        a, b = sorted((self.find(x), self.find(y)))
        if a != b:
            self.parent[b] = a
            self.steps[rule] += 1

    def rebuild(self):
        while True:
            previous = sum(self.steps.values())
            self.table.clear()
            for i, (op, *args) in enumerate(self.edges):
                edge = (op, *(self.find(j) for j in args))
                self.merge(i, self.table.setdefault(edge, i), "congruence")
            if sum(self.steps.values()) == previous:
                return

    def rewrite(self):
        one = self.add("1")
        by_class = {}
        for edge, i in self.table.items():
            by_class.setdefault(self.find(i), []).append(edge)
        for (f, *args), i in list(self.table.items()):
            if not args:
                continue
            x, y = args
            if f in ("*", "+"):
                self.merge(i, self.add(f, y, x), "commute")
                for child in by_class.get(x, ()):
                    if child[0] == f:
                        self.merge(i, self.add(f, child[1], self.add(f, child[2], y)), "associate")
            if f in ("*", "/") and self.find(y) == self.find(one):
                self.merge(i, x, "unit")
            if f == "/":
                if self.find(x) == self.find(y):
                    self.merge(i, one, "cancel")
                for child in by_class.get(x, ()):
                    if child[0] == "*" and self.find(child[2]) == self.find(y):
                        self.merge(i, child[1], "cancel_factor")
            if f == "+":
                for a, b in product(by_class.get(x, ()), by_class.get(y, ())):
                    if a[0] == b[0] == "*" and self.find(a[1]) == self.find(b[1]):
                        rhs = self.add("*", a[1], self.add("+", a[2], b[2]))
                        self.merge(i, rhs, "factor")

    def saturate(self, rounds=5):
        for _ in range(rounds):
            prior = len(self.edges), sum(self.steps.values())
            try:
                self.rewrite()
            except OverflowError:
                self.rebuild()
                return "budget"
            self.rebuild()
            if prior == (len(self.edges), sum(self.steps.values())):
                return "fixed_point"
        return "round_limit"

    def extract(self, root):
        best = {}
        for _ in range(len(self.edges)+1):
            changed = False
            for (op, *args), node in self.table.items():
                i = self.find(node)
                if any(c not in best for c in args):
                    continue
                cost = 1+sum(best[c][0] for c in args)
                if i not in best or cost < best[i][0]:
                    tree = (op, *(best[c][1] for c in args)) if args else op
                    best[i] = cost, tree
                    changed = True
            if not changed:
                break
        return best[self.find(root)][1]


def simplify(tree, limit=63, budget=1024):
    au = mag._au()
    size = au.validate(tree, limit)
    graph = Graph(budget)
    root = graph.insert(tree)
    stop = graph.saturate()
    result = graph.extract(root)
    final = au.validate(result, limit)
    if final > size or not equivalent(tree, result):
        raise IntegrityError("extraction lacks exact identity")
    return result, dict(initial=size, final=final, nodes=len(graph.edges),
                        rules=dict(graph.steps), stop=stop)
