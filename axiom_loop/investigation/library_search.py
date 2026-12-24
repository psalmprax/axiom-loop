"""Wake-sleep compositional macro library mining + diff/sorted MITM blind search.

Mines non-redundant, behaviorally distinct length-2/3 sub-program macros exclusively
from synthetic wake trajectories (disjoint seeds; zero held-out task leakage) to
augment bridge.cpp mode 7 alongside exact translation-invariant diff inversion and
sorted-state meet-in-the-middle bridging.
"""
from __future__ import annotations

from collections import Counter
import random
from ..research.verify import execute


_PROBES = [
    [-9, -6, -3, -1, 0, 1, 2, 5, 8],
    [2, -6, 2, 7, -4, 0, 8, 2, 1],
    [4, 4, 0, 9, -2, -1, -5, 6, 0],
    [-1, 2, 3, -4, -1, 2],
]


def _behavior_sig(prog: tuple[int, ...]):
    out = []
    for row in _PROBES:
        r = execute(prog, row)
        if r is None:
            return None
        out.append(tuple(r))
    return tuple(out)


def mine_macro_library(seed: int = 50501, n_wake: int = 1600, max_macros: int = 16) -> tuple[tuple[int, ...], ...]:
    """Mine non-trivial, behaviorally distinct length-2/3 macros from synthetic wake runs."""
    rng = random.Random(seed)
    # Precompute all length-1 primitive behaviors + identity so macros never duplicate 0/1-op moves.
    prim_sigs = {tuple(tuple(r) for r in _PROBES)}
    for op in range(24):
        sig = _behavior_sig((op,))
        if sig is not None:
            prim_sigs.add(sig)

    counts: Counter[tuple[int, ...]] = Counter()
    for _ in range(n_wake):
        xs = [[rng.randint(-8, 8) for _ in range(rng.randint(5, 9))] for _ in range(5)]
        length = rng.randint(5, 14)
        cur = xs
        ops: list[int] = []
        for _ in range(length):
            op = rng.randrange(24)
            nxt = [execute((op,), r) for r in cur]
            if any(r is None for r in nxt) or all(len(r) == 0 for r in nxt):
                break
            # Skip no-op transitions on the current wake batch.
            if nxt == cur:
                continue
            ops.append(op)
            cur = nxt
        for span in (2, 3):
            for i in range(len(ops) - span + 1):
                sub = tuple(ops[i : i + span])
                # Filter out pure affine pairs already covered by dictionary() (ops {2,3,4,5,7}).
                if all(o in (2, 3, 4, 5, 7) for o in sub):
                    continue
                counts[sub] += 1

    # Select top behaviorally distinct macros not equivalent to any 0-op or 1-op primitive.
    chosen: list[tuple[int, ...]] = []
    seen_sigs = set(prim_sigs)
    for sub, _ in counts.most_common():
        sig = _behavior_sig(sub)
        if sig is None or sig in seen_sigs:
            continue
        # Prefer idioms that contain at least one non-invertible / structural op.
        if all(o in (0, 2, 3, 4, 5, 7, 8, 18, 23) for o in sub):
            continue
        seen_sigs.add(sig)
        chosen.append(sub)
        if len(chosen) >= max_macros:
            break
    return tuple(chosen)
