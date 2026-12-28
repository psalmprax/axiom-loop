"""Find commuting pairs in unconditional CX runs of a pinned full KMB v2.

The separate proof replay checks each pair against the original intervening
gates, even when some of those gates are also removed. All non-CX operations
and all classical guard boundaries are barriers.
"""

import argparse
import json
from pathlib import Path

import numpy as np
from omega_r9_prune_clean import parse, sha, splice

R11 = "89c87e70e977f90065561ca4fa2fd68ba0e454b5c1bb81bc04c38a62c9da7177"


def columns(src):
    _, counts, _, sections, _ = parse(src)

    def col(k, dtype):
        pos, size = sections[k]
        return np.memmap(
            src,
            mode="r",
            dtype=dtype,
            offset=pos,
            shape=(size // np.dtype(dtype).itemsize,),
        )

    ops, control, target = col(1, "u1"), col(5, "<u4"), col(6, "<u4")
    if (
        len(ops) != counts[0]
        or len(control) != counts[2]
        or len(control) != len(target)
    ):
        raise ValueError("KMB counts")
    return ops, control, target


def propose(ops, ctrl, target, block=1 << 20):
    depth = ordinal = 0
    for start in range(0, len(ops), block):
        part = ops[start : start + block]
        guards = depth + np.cumsum((part == 129).astype("i4") - (part == 1))
        if guards.min() < 0:
            raise ValueError("guard underflow")
        depth = int(guards[-1])
        valid = (part == 33) & (guards == 0)
        two = (part & 48) == 32
        j = ordinal + np.cumsum(two) - 1
        ordinal += int(two.sum())
        # Restrict to runs of >=2. Discard cross-block opportunities.
        idx = np.flatnonzero(
            valid & (np.r_[False, valid[:-1]] | np.r_[valid[1:], False])
        )
        last = -2
        seen, reads, writes = {}, {}, {}
        for i, a, b in zip(
            idx.tolist(), ctrl[j[idx]].tolist(), target[j[idx]].tolist()
        ):
            if last + 1 != i:
                seen.clear()
                reads.clear()
                writes.clear()
            first = seen.pop((a, b), None)
            if first is not None and max(writes.get(a, -1), reads.get(b, -1)) < first:
                yield start + first, start + i
            else:
                seen[a, b] = i
            writes[b] = reads[a] = last = i
    if depth or ordinal != len(ctrl):
        raise ValueError("unbalanced guards or operands")


def replay(ops, ctrl, target, pairs):
    # Independent ordinal scan, guard count and direct support replay.
    pairs = sorted(pairs)
    used = set()
    offset = nesting = k = 0
    for start in range(0, len(ops), 2**21):
        chunk = ops[start : start + 2**21]
        ordinals = np.cumsum(((chunk >> 4) & 3) == 2) + offset - 1
        levels = nesting + np.cumsum(chunk == 129) - np.cumsum(chunk == 1)
        if levels.min() < 0:
            raise ValueError("guard underflow")
        while k < len(pairs) and pairs[k][0] < start + len(chunk):
            i, j = pairs[k]
            if (
                not start <= i < j < len(ops)
                or i in used
                or j in used
                or levels[i - start]
                or not np.all(ops[i : j + 1] == 33)
            ):
                raise ValueError("guard, boundary, opcode or duplicate")
            a = int(ordinals[i - start])
            b = a + j - i
            if (
                ctrl[a] != ctrl[b]
                or target[a] != target[b]
                or ctrl[a] == target[a]
                or np.any(ctrl[a + 1 : b] == target[a])
                or np.any(target[a + 1 : b] == ctrl[a])
            ):
                raise ValueError("not commuting identical CX")
            used.update((i, j))
            k += 1
        offset = int(ordinals[-1]) + 1
        nesting = int(levels[-1])
    if k != len(pairs) or nesting or offset != len(ctrl):
        raise ValueError("incomplete replay")
    return sorted(used)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for name in ("source", "destination", "proof"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    if sha(args.source) != R11:
        raise ValueError("unrecognized source")
    cols = columns(args.source)
    pairs = list(propose(*cols))
    print("proposed", len(pairs), flush=True)
    ids = replay(*cols, pairs)
    with args.proof.open("x") as out:
        for i in ids:
            print(i, 33, file=out)
    if ids:
        result = splice(args.source, args.destination, args.proof)
        result.update(
            status="VERIFIED_COMMUTING_CX_PAIRS_AND_COLUMN_READBACK",
            pair_count=len(pairs),
            proof_sha256=sha(args.proof),
        )
        print(json.dumps(result), flush=True)
