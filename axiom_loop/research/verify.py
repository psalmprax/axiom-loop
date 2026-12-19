"""Independent semantics for accepted answers. No access to generator labels."""
from fractions import Fraction
from itertools import accumulate

from ..domains import nnps, maggrav as mag

MAX_PROGRAM = 25
MAX_TREE = 31


def execute(program, seq):
    """Second implementation of the pinned list language, including overflow."""
    a = list(seq)
    for op in program:
        if op == 0:
            a = list(reversed(a))
        elif op == 1:
            a = sorted(a)
        elif 2 <= op <= 9:
            fn = (lambda x: x+1, lambda x: x-1, lambda x: 2*x, lambda x: 3*x,
                  lambda x: x//2, lambda x: -x, lambda x: x*x, abs)[op-2]
            a = list(map(fn, a))
        elif 10 <= op <= 13:
            pred = (lambda x: x % 2 == 0, lambda x: x % 2, lambda x: x > 0, lambda x: x < 0)[op-10]
            a = list(filter(pred, a))
        elif op in (14, 15):
            a = a[:op-12]
        elif op in (16, 17):
            a = a[op-15:]
        elif op == 18:
            a = list(accumulate(a))
        elif op == 19:
            a = list(accumulate(a, max))
        elif op == 20:
            a = list(dict.fromkeys(a))
        elif op == 21:
            a = [y-x for x, y in zip(a, a[1:])]
        elif op == 22:
            a = a[:-1]
        elif op == 23:
            a = a[1:] + a[:1]
        else:
            raise ValueError("invalid instruction")
        if any(abs(x) > 10**9 for x in a):
            return None
    return a


def rational(tokens, r, s):
    stack = []
    for t in reversed(tokens):
        if 3 <= t < 6:
            stack.append(((Fraction(1), r, s)[t-3], t != 5))
        elif 0 <= t < 3 and len(stack) >= 2:
            a, pa = stack.pop()
            b, pb = stack.pop()
            if t == 0:
                stack.append((a+b, pa or pb))
            elif t == 1:
                stack.append((a*b, pa and pb))
            elif pb:
                stack.append((a/b, pa))
            else:
                raise ValueError("denominator can vanish")
        else:
            raise ValueError("invalid expression")
    if len(stack) != 1:
        raise ValueError("incomplete expression")
    return stack[0][0]


def replay(domain, task, answer):
    """Recheck every supplied row, with the entire feasible scale interval frozen."""
    if not answer or any(type(t) is not int for t in answer):
        return False
    if domain == "nnps":
        return (answer[-1] == nnps.END and len(answer) <= MAX_PROGRAM+1
                and all(0 <= t < nnps.END for t in answer[:-1])
                and bool(task["ins"]) and len(task["ins"]) == len(task["outs"])
                and all(execute(answer[:-1], a) == b for a, b in zip(task["ins"], task["outs"])))
    if domain != "mag" or len(answer) > MAX_TREE or not task["train"] or not task["holdout"]:
        return False
    lo, hi = Fraction(-10), Fraction(10)
    try:
        for split in ("train", "holdout"):
            for row in task[split]:
                r, s, low, high = map(Fraction, row[2:])
                v = rational(answer, r, s)
                if v == 0:
                    if not low <= 0 <= high:
                        return False
                elif split == "train":
                    lo, hi = max(lo, low/v), min(hi, high/v)
                    if lo > hi or lo == hi == 0:
                        return False
                elif not low <= v*lo <= v*hi <= high:
                    return False
    except (ValueError, ZeroDivisionError):
        return False
    return True


def checker(domain, task, extended=False):
    """Standard tasks keep the source limits. Extended trials use the same project arithmetic."""
    if domain == "nnps":
        check = nnps.context(task).verify
        limit = (MAX_PROGRAM if extended else nnps.MAX_NODES-1) + 1
        return lambda a: (0 < len(a) <= limit and a[-1] == nnps.END
                          and all(0 <= t < nnps.END for t in a[:-1]) and check(a))
    if domain != "mag":
        raise ValueError(domain)
    au = mag._au()
    rows = [au.records([mag._dec(au, r) for r in task[k]]) for k in ("train", "holdout")]
    limit = MAX_TREE if extended else mag.MAX_NODES

    def check(a):
        if not 0 < len(a) <= limit or any(type(t) is not int or not 0 <= t < 6 for t in a):
            return False
        try:
            tree = mag.to_tree(mag.to_answer(a))
            au.validate(tree, limit)
        except (ValueError, IndexError, StopIteration):
            return False
        scale = mag.train_interval(au, tree, rows[0])
        return scale is not None and mag.robust(au, tree, scale, rows[1])
    return check
