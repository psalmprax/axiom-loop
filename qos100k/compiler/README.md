# QOS100K: exact reversible arithmetic compiler

## Scope

This module compiles one supported class of reversible arithmetic: a contiguous block of CCX gates sharing a common control c, with disjoint data-input bank x and data-output bank y. It transforms the exact Boolean permutation

    (c,x,y) -> (c,x,y xor c A x),      A over GF(2).

All input, output and intermediate wires may be arbitrarily dirty. No ancillas, extra qubits, measurements or approximations are required. Other gate types are literal barriers; unsafe mixed-control/dependent runs are split, and components beyond the exact resource cap are retained as conventional commuting updates. This is not a universal quantum compiler or a simulation of an arbitrary 100,000-qubit statevector.

## Exact theorem and certificate

Choose reversible binary basis changes P,Q so that Q A P^-1 = D, where D has rank(A) unit diagonal pivots (possibly arbitrary physical pivot row/column pairs). Apply P on x, Q on y, then rank(A) CCX gates from the pivot x coordinates to the corresponding pivot y coordinates, controlled by c. Undo Q and P. The output is exactly y xor c A x, with x and c restored. The construction is an exact permutation on every computational basis assignment; equality therefore extends by linearity to every coherent superposition, independent of how the state is represented.

An independent checker symbolically propagates Boolean ANF over original dirty input/output variables and product monomials c*x_i. It verifies every input/output identity and independently computes rank by a column-space XOR basis. This is separate from the constructive row/column elimination. V2 avoids physical pivot swaps, evaluates three independent pivot policies (first, minimum sparse degree, Markowitz) and retains verified V1/fanout candidates if better. Every selected component is ANF-checked. No unchecked candidate is promoted.

### Exact minimum for the fixed 100,000-wire benchmark functions

For measurement-free classical reversible X/CX/SWAP/CCX circuits, consider the vector space of Boolean functions modulo affine functions of the original logical input. X,CX,SWAP introduce no additional dimension; a CCX introduces at most one new product polynomial. After k CCX gates, the span of nonlinear quotient classes of output coordinates has dimension at most k, regardless of arbitrary dirty intermediate states or extra clean scratch. For the fixed block function, output nonlinear terms are independent precisely to rank(A): the monomials c*x_i are linearly independent. Across the disjoint benchmark blocks, controls and inputs are distinct, so the global output nonlinear dimension is the sum of ranks. Therefore the sum of ranks is a lower bound for **any measurement-free X/CX/SWAP/CCX implementation of these fixed functions**, including those using additional scratch. Our compiler achieves that lower bound without extra qubits.

This does not prove a lower bound for arbitrary quantum gate sets, Clifford+T decompositions, measurement-based computation, different input promises or arbitrary other circuits. It does not imply a general 100,000-qubit virtual quantum computer can run arbitrary entangled computations efficiently. The rank/minimality theorem is conventional algebra applied to a concrete executable compiler.

## Full-width benchmark results

Each workload uses all 100,000 distinct physical indices in nonzero controlled updates, with varied block dimensions, low-rank and full-rank cases, randomized wire placements and control order. No unused-qubit padding. Both primary and independent heldout source circuits are fixed by seed and SHA. Strong baseline performs exact row parity or column fanout factoring with min(nonzero rows, nonzero columns) CCX, no extra scratch. Conventional baseline emits one CCX per nonzero A entry; no artificial duplicate padding.

| Metric | Primary | Heldout |
|---|---:|---:|
| Used qubits | 100,000 | 100,000 |
| Distinct heterogeneous blocks | 1,171 | 1,159 |
| Conventional CCX | 1,268,458 | 1,202,942 |
| Strong fanout CCX | 42,184 | 42,062 |
| **V1/V2 optimal CCX** | **10,786** | **12,142** |
| CCX reduction vs conventional | 99.1497% | 98.9906% |
| CCX reduction vs strong | 74.4311% | 71.1331% |
| V1 CX | 572,998 | 679,254 |
| V2 CX | 471,950 | 531,562 |
| V2 total operations | 482,736 | 543,704 |
| V2 total gate reduction vs V1 | 17.309% | 21.361% |
| V2 compressed circuit bytes | 1,491,841 | 1,676,475 |

V1 independent Python bitplane replay executes 128 dirty basis trajectories per arm per workload, all 12.8 million output-wire bit comparisons exact. V2 repeats 128 lanes and exact hashes against the same source/target. Symbolic identities primary100,228 and heldout100,313 (some controls shared by multiple connected components), all exact. Sixty-four deliberately omitted CCX controls per workload rejected. Eleven pytest tests include 64 exhaustive random bilinear truth tables and direct nonlinear output dimension, 40+100 mixed-dependent circuits, 3,000 no-swap random component proofs, full-rank/no-fake-gain, invalid input/resource caps and exact coherent amplitude permutation on an arbitrary complex vector.

Independent native C++ uint64 bitplane replay loads the literal source, strong, V1 and V2 circuits, executes two warmup rounds plus 24 randomized timed rounds per workload against a separate direct row oracle. 1,664 actual dirty basis trajectories per arm per workload (3,328 across both); 166.4 million output bit comparisons per arm per workload, all exact. Host-local median actual ordered-gate execution times (one measured environment, excludes load/compile):

| Arm | Primary median | Heldout median |
|---|---:|---:|
| Conventional | 2.109 ms | 1.934 ms |
| Strong | 3.663 ms | 3.354 ms |
| V1 | 1.053 ms | 1.255 ms |
| V2 | 0.893 ms | 0.997 ms |

V2 native bitplane speedups 2.36× and 1.94× versus conventional; 4.10× and 3.36× versus strong. These are native computational-basis trajectory timings for this specific workload, not general quantum speedup or physical hardware Toffoli timing. V2 increases compile time compared with V1, so a runtime can retain cheaper V1 selection if compilation cost dominates.

## API and reproduction

```python
from qos100k.compiler import optimize_v2, optimize_circuit_v2
out = optimize_v2(5, [['CCX',0,1,3],['CCX',0,2,3],
                      ['CCX',0,1,4],['CCX',0,2,4]])
assert out['receipt']['candidate_toffoli_like'] == 1
assert out['receipt']['verified']
```

`optimize(n,gates)` returns ordered candidate gate lists, exact receipt and a separately generated stronger baseline. `optimize_circuit` accepts `{'version':'qos.circuit.v1','qubits':n,'gates': [...], 'measure': [...]}` and preserves terminal measure indices. Supported gates validate names, arities and coordinates. Unrecognized or invalid operations refuse; proof execution refuses Python `-O`; component cap is explicit. CCX and CCZ are counted as Toffoli-like in the generic interface, not T-equivalent Clifford synthesis. V1 and V2 are explicit versioned APIs; OS owner chooses promotion. No untrusted code execution.

Run from workspace root:

```sh
python qos100k/compiler/benchmark.py --qubits 100000
python qos100k/compiler/benchmark.py --qubits 100000 --heldout
python qos100k/compiler/benchmark_v2.py primary
python qos100k/compiler/benchmark_v2.py heldout
g++ -O3 -std=c++17 qos100k/compiler/native_replay.cpp -o qos100k/compiler/native_replay
python qos100k/compiler/native_fixture.py primary --out /tmp/qos-primary
qos100k/compiler/native_replay /tmp/qos-primary 24
python qos100k/compiler/native_fixture.py heldout --out /tmp/qos-heldout
qos100k/compiler/native_replay /tmp/qos-heldout 24
python -m pytest -q qos100k/compiler/test_optimizer.py qos100k/compiler/test_optimizer_v2.py
```

`output/` contains canonical gzip circuit artifacts, independent target matrices, versioned proof and replay receipts. Their SHA-256 commitments are included in receipts and `SHA256SUMS`. Native temporary compact fixtures and compiled executable can be regenerated; they need not be distributed. All computation here was local. No claim of literal 2^100000 executions: this analytical basis-state coverage follows exact algebra; actual executed lanes are separately counted.
