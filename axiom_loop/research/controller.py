"""Budgeted hybrid inference. Inverse search also reads visible list examples."""
from dataclasses import dataclass
from itertools import islice, product

from .. import rsi
from ..domains import nnps
from ..core import IntegrityError
from . import inverse, policy, symbolic, verify
from .learning import Index, Bank

ABLATIONS = ("memory", "failure", "composition", "adaptive", "neural", "symbolic", "inverse")


@dataclass
class Outcome:
    answer: tuple | None
    cost: float
    spent: float
    checks: int
    route: str | None
    failures: list


def enumerate_answers(domain, bound):
    if domain == "nnps":
        for length in range(1, bound):
            for a in product(range(nnps.END), repeat=length):
                yield a + (nnps.END,)
    else:
        for answers in symbolic.catalogue().values():
            yield from answers


def repair(domain, bases, index, bound):
    for a in bases[:12]:
        yield from index.repair[a][:3]
    for a in bases[:4]:
        if domain == "nnps":
            yield symbolic.simplify(a)
            for i in range(len(a)-1):
                yield a[:i]+a[i+1:]
    for t in range(24 if domain == "nnps" else 6):
        for a in bases[:4]:
            for i, old in enumerate(a):
                if domain == "nnps":
                    if len(a) < bound:
                        yield a[:i]+(t,)+a[i:]
                    if old == nnps.END:
                        continue
                elif (old < 3) != (t < 3):
                    continue
                if old != t:
                    yield a[:i]+(t,)+a[i+1:]


class Controller:
    def __init__(self, archive, net, code=None, disabled=None):
        if disabled is not None and disabled not in ABLATIONS:
            raise ValueError(disabled)
        self.archive, self.net, self.disabled = archive, net, disabled
        self.code = {d: policy.validate((code or policy.DEFAULT)[d], d) for d in rsi.DOMAINS}
        self.index = {d: Index(archive, d) for d in rsi.DOMAINS}
        self.bank = Bank(self.index["nnps"])
        self.laws = symbolic.catalogue()

    def schedule(self, domain, prompt):
        code = self.code[domain]
        if self.disabled == "adaptive":
            return policy.DEFAULT[domain]
        # Contextual routing: revisit the most successful source for this prompt.
        return sorted(code, key=lambda x: -self.archive.routes[domain, prompt, x[0]])

    def enabled(self, name):
        return self.disabled != {"lookup": "memory", "repair": "failure", "compose": "composition",
                                 "law": "symbolic", "net": "neural", "enumerate": "symbolic"}[name]

    def stream(self, name, domain, prompt, bases, bound):
        index = self.index[domain]
        if name == "lookup":
            return iter(bases)
        if name == "law":
            return iter(self.laws.get(prompt, ()))
        if name == "net":
            return self.bank.rank(self.net, prompt, 4096)
        if name == "repair":
            return repair(domain, bases, index, bound)
        if name == "compose":
            return symbolic.compose(domain, bases, index.macros, bound)
        return enumerate_answers(domain, bound)

    def trace(self, domain, prompt, accepted):
        """Ranks of a verified development answer. Used for proposal selection only."""
        bases = self.index[domain].nearest(prompt, True)
        bound = rsi.DOMAINS[domain].GRAMMAR.max_nodes
        trace = {}
        for op, _ in self.code[domain]:
            rank = count = 0
            for count, a in enumerate(islice(self.stream(op, domain, prompt, bases, bound), 4096), 1):
                if a == accepted:
                    rank = count
                    break
            trace[op] = [rank, count]
        return trace

    def solve(self, domain, task, budget, extended=False):
        mod = rsi.DOMAINS[domain]
        text = mod.prompt_text(task)
        bound = mod.GRAMMAR.max_nodes
        if extended:
            bound = verify.MAX_PROGRAM+1 if domain == "nnps" else verify.MAX_TREE
        check = verify.checker(domain, task, extended)
        spent = checks = 0
        rejected, seen = [], set()
        bases = None
        if not 0 < budget <= 10**8:
            raise ValueError("invalid budget")

        def failed():
            return Outcome(None, budget+1, spent, checks, None, rejected)

        if budget < 50:
            return failed()
        spent += 50
        schedule = self.schedule(domain, text)
        if domain == "nnps" and self.disabled != "inverse":
            # Reserve room for semantic joins before long enumeration tails.
            schedule = [(name, min(limit, 1050 if name == "net" else 350))
                        for name, limit in schedule] + [("inverse", 6600)]
        for name, limit in schedule:
            if name != "inverse" and not self.enabled(name) and not (name == "enumerate" and domain == "nnps"):
                continue
            if name in ("lookup", "repair", "compose") and bases is None:
                if spent + 600 > budget:
                    return failed()
                spent += 600
                bases = self.index[domain].nearest(text, self.disabled != "failure")
            setup = 250 if name == "inverse" else policy.SETUP[name]
            if spent + setup > budget:
                return failed()
            spent += setup
            stream = (inverse.search(task, self.index[domain].macros, bound-1) if name == "inverse"
                      else self.stream(name, domain, text, bases, bound))
            for _ in range(limit):
                if spent + 6 > budget:
                    return failed()
                spent += 6
                a = next(stream, None)
                if a is None:
                    break
                if not a or len(a) > bound or a in seen:
                    continue
                seen.add(a)
                if spent + mod.VERIFY_TICKS > budget:
                    return failed()
                spent += mod.VERIFY_TICKS
                checks += 1
                if check(a):
                    if not verify.replay(domain, task, a):
                        raise IntegrityError("independent verifier disagreement")
                    return Outcome(a, spent, spent, checks, name, rejected)
                if len(rejected) < 6:
                    rejected.append(a)
        return failed()
