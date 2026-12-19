"""Bottom-up synthesis and edit operators. All hits are untrusted proposals."""
import math
from collections import Counter, defaultdict
from functools import lru_cache

from ..domains import maggrav as mag, nnps


@lru_cache(maxsize=1)
def catalogue():
    """Enumerate positive-domain trees to nine nodes by semantic dynamic programming.

    Floating-point vectors only index proposals. Keep the absolute scale in the
    dedup key because a common factor can change feasibility at the scale cap.
    """
    axes = tuple((float(r), float(s)) for r, s in mag.TRAIN_RS)
    levels = {1: [((3,), (1.,)*len(axes), True), ((4,), tuple(r for r, s in axes), True),
                  ((5,), tuple(s for r, s in axes), False)]}
    seen = set()
    index = defaultdict(list)
    for n in range(1, 10, 2):
        if n > 1:
            rows = levels[n] = []
            for i in range(1, n, 2):
                for a, x, pa in levels[i]:
                    for b, y, pb in levels[n-1-i]:
                        for op in range(3):
                            if op == 2:
                                if not pb:
                                    continue
                                v, pos = tuple(u/w for u, w in zip(x, y)), pa
                            elif a > b:
                                continue
                            elif op == 0:
                                v, pos = tuple(u+w for u, w in zip(x, y)), pa or pb
                            else:
                                v, pos = tuple(u*w for u, w in zip(x, y)), pa and pb
                            key = (tuple(round(u, 10) for u in v), pos)
                            if key not in seen:
                                seen.add(key)
                                rows.append(((op, *a, *b), v, pos))
        for a, x, _ in levels[n]:
            prompt = ",".join(f"{math.log2(v/x[0]):+.1f}" for v in x)
            index[prompt].append(a)
    return {p: tuple(a) for p, a in index.items()}


def fragments(domain, answer):
    if domain == "nnps":
        for size in (2, 3):
            for i in range(len(answer)-size):
                yield answer[i:i+size]
    else:
        for i, t in enumerate(answer):
            if t < 3:
                slots = 1
                for j in range(i, len(answer)):
                    slots += 1 if answer[j] < 3 else -1
                    if slots == 0:
                        if j-i < 7:
                            yield answer[i:j+1]
                        break


def mine(domain, answers):
    freq = Counter(f for a in answers for f in fragments(domain, a))
    return [f for f, n in freq.most_common(48) if n >= 2]


def compose(domain, bases, macros, bound):
    """Splice an observed subprogram or replace a leaf with a whole subtree."""
    for frag in macros:
        for a in bases[:8]:
            if len(a)+len(frag)-int(domain == "mag") > bound:
                continue
            if domain == "nnps":
                yield frag + a
                yield a[:-1] + frag + (nnps.END,)
                for i in range(1, len(a)-1):
                    yield a[:i]+frag+a[i:]
            else:
                for i, t in enumerate(a):
                    if t >= 3:
                        yield a[:i]+frag+a[i+1:]


def simplify(a):
    """Local identities valid on all bounded lists, without changing overflow."""
    out = []
    for op in a:
        if out and (out[-1], op) in ((0, 0), (7, 7)):
            out.pop()
        elif out and out[-1] == 0 and op == 1:
            out[-1] = 1
        elif not (out and out[-1] == op and op in (1, 9, 10, 11, 12, 13, 14, 15, 19, 20)):
            out.append(op)
    return tuple(out)
