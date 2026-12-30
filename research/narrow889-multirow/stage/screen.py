"""Screen pairs of CCX separated only by CX on the frozen 889Q decoder."""
from collections import Counter
import json
import struct
import sys
import numpy as np
from replay import BASE
import hashlib


def screen(path):
    with open(path, "rb") as src:
        if hashlib.file_digest(src, "sha256").hexdigest() != BASE["circuit_sha256"]:
            raise ValueError("unexpected decoder")
    raw = np.memmap(path, dtype="u1", mode="r")
    offset = 104
    for _ in range(struct.unpack_from("<I", raw, 28)[0]):
        offset += 16 + struct.unpack_from("<Q", raw, offset + 8)[0]
    sections = {}
    while offset < len(raw):
        key, size = struct.unpack_from("<QQ", raw, offset)
        sections[key] = raw[offset + 16:offset + 16 + size]
        offset += 16 + size
    ops = sections[1]
    a, b, t, u, v = (sections[i].view("<u4") for i in range(2, 7))
    pos = np.flatnonzero((ops & 48) == 48)
    if len(pos) != len(a) or len(pos) != BASE["static_T"]:
        raise ValueError("three-qubit column mismatch")
    # Offsets into the two-qubit columns immediately before each triple.
    cursor = np.cumsum((ops & 48) == 32, dtype=np.uint32)[pos]
    data = Counter()
    bit = [1 << i for i in range(BASE["width"])]
    for i in np.flatnonzero((ops[pos[1:]] == 49) & (ops[pos[:-1]] == 49)):
        data["neighboring_ccx"] += 1
        lo, hi = pos[i]+1, pos[i+1]
        if hi-lo != cursor[i+1]-cursor[i] or (ops[lo:hi] != 33).any():
            continue
        data["cx_only_pairs"] += 1
        # Pull the second pair of linear controls back into the first frame.
        x, y = bit[a[i+1]], bit[b[i+1]]
        target = bit[t[i+1]]
        for k in range(int(cursor[i+1])-1, int(cursor[i])-1, -1):
            c, d = bit[u[k]], bit[v[k]]
            if x & d:
                x ^= c
            if y & d:
                y ^= c
            if target & c:
                target ^= d
        z = bit[t[i]]
        if (x | y) & z or (bit[a[i]] | bit[b[i]]) & target:
            data["nonlinear_dependency"] += 1
            continue
        # In the independent case, a single product can generate both updates
        # iff the two quadratic forms coincide, or share a factor and direction.
        ab = {bit[a[i]], bit[b[i]], bit[a[i]] ^ bit[b[i]]}
        common = len(ab.intersection({x, y, x ^ y}))
        if common == 3 or (common and target == z):
            data["fusion_candidates"] += 1
        else:
            data["independent_but_incompatible"] += 1
    data.setdefault("fusion_candidates", 0)
    return dict(circuit_sha256=BASE["circuit_sha256"], **data)


if __name__ == "__main__":
    print(json.dumps(screen(sys.argv[1]), indent=2))
