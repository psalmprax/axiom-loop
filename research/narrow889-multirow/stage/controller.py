"""Parity-pruned six-bit packed-history controller. Uses the frozen G emitter."""
import json
import sys
from pathlib import Path

import numpy as np
import kickmix as km

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "liveness"))
from controller_two import G, state


def make(k):
    if type(k) is not int or not 0 <= k <= 34:
        raise ValueError("prefix must be an integer in [0,34]")
    controls = []
    n = 0
    for _ in range(k // 2):
        controls.extend([[n, n + 1], [n, n + 2]])
        n += 3
    if k % 2:
        controls.append([n])
        n += 1
    inputs = n
    f, hits, c = [list(range(n + i, n + i + 6)) for i in (0, 6, 12)]
    flag = n + 18
    outputs = [n + 19, n + 20]
    g = G()
    g.width = n + 21
    borrowed = outputs[0]
    for j in reversed(range(k.bit_length())):
        start = len(g.ops)
        for bit in range(j + 1, k.bit_length()):
            g.inc(f[bit - 1:], [c[bit]], borrowed)
        if j:
            g.inc(f[j - 1:], [], borrowed)
        # A walk with unit steps must hit T before passing it. Its first
        # hit has i >= T >= 2**j and i = T (mod 2). Ignore other indices.
        for i, ctrl in enumerate(controls, 1):
            g.inc(f, ctrl, borrowed)
            if i < 1 << j or (i % 2) != int(j == 0):
                continue
            g.toggle_le(f, flag, i // 2, borrowed)
            # At most ceil(k/2) selected prefixes. Use only the low bits.
            g.inc(hits[:((k + 1) // 2).bit_length()], [flag], borrowed)
            g.toggle_le(f, flag, i // 2, borrowed)
        end = len(g.ops)
        g.nonzero(hits[:((k + 1) // 2).bit_length()], c[j], borrowed)
        g.ops.extend(reversed(g.ops[start:end]))
    for ctrl in controls:
        g.inc(f, ctrl, borrowed)
    g.add(hits, f, 1, borrowed)
    g.add(hits, c, 0, borrowed)
    g.const_sub(hits, k, borrowed)
    end = len(g.ops)
    # f is available as dirty workspace during the two output toggles.
    g.toggle_le(hits, outputs[1], 34 - k, f[0])
    g.toggle_le(hits, outputs[1], 0, f[0])
    if not k % 2:
        g.toggle_le(hits, outputs[0], 0, f[0])
    g.toggle_le(hits, flag, 34 - k, f[0])
    g.ccx(c[0], flag, outputs[0])
    g.toggle_le(hits, flag, 34 - k, f[0])
    g.ops.extend(reversed(g.ops[:end]))
    return g, g.width, inputs, outputs, controls


def check(k):
    g, n, inputs, outputs, _ = make(k)
    rng = np.random.default_rng(20261230 + k)
    if k <= 10:
        words = ((np.arange(1 << k)[:, None] >> np.arange(k)) & 1).astype(bool)
    else:
        words = rng.integers(0, 2, (1024, k), dtype=np.uint8).astype(bool)
        # Boundary minima, opposite monotone walks, parity and bounce cases.
        for j in range(k + 1):
            words[2*j] = np.arange(k) >= j
            words[2*j+1] = np.arange(k) < j
    count = len(words)
    init = np.zeros((n, count), dtype=bool)
    for i in range(k // 2):
        a, b = words[:, 2*i:2*i+2].T
        tag = a | b
        init[3*i] = tag
        for offset, value in enumerate((a, b), 1):
            init[3*i+offset] = np.where(tag, value, rng.integers(0, 2, count))
    if k % 2:
        init[inputs - 1] = words[:, -1]
    init[outputs] = rng.integers(0, 2, (2, count))
    expected = init.copy()
    expected[outputs] ^= np.array([state(w)[0] for w in words], dtype=bool).T
    lines = [f"APPEND_TO_REGISTER q{i} r0" for i in range(n)] + ['REGISTER r0 "data"']
    lines.extend(op + " " + " ".join(f"q{i}" for i in q) for op, *q in g.ops)
    probe = rng.integers(0, 2, n).astype(bool)
    lines.extend(f"Z q{i}" for i in np.flatnonzero(probe))
    circuit = km.Circuit("\n".join(lines)+"\n")
    sim = km.Simulator(batch_size=count, seed=804 + k, counting_operations=True)
    sim.use_same_registers_as(circuit)
    indices = km.array([km.q(i) for i in range(n)])
    sim.write_across_shots(indices, init)
    sim.do(circuit)
    np.testing.assert_array_equal(sim.read_across_shots(indices), expected)
    np.testing.assert_array_equal(sim.read_phase_flipped_across_shots().reshape(-1),
                                  np.bitwise_xor.reduce(expected[probe], axis=0))
    return dict(prefix=k, lanes=count, workspace=n-inputs,
                ccx=int(circuit.operation_statistics().num_toffoli_like),
                instructions=len(g.ops))


if __name__ == "__main__":
    rows = [check(k) for k in range(35)]
    print(json.dumps(dict(scope="packed controller only", cases=rows,
                          signed_lanes=sum(r["lanes"] for r in rows)), indent=2))
