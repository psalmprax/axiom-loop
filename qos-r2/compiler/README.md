# QOS R2: exact nonlinear rank and affine geometry transfer
The V3 compiler is a strict additive improvement to V2. It operates on the
same reversible shared-control bilinear map `(c,x,y) -> (c,x,y XOR cAx)`
over GF(2), preserving arbitrary dirty inputs/outputs and coherent
computational-basis permutations. It does not change qubit count or claim
general quantum statevector simulation.

* Exact rank reduction: sum of independent block ranks is a provable global
  CCX minimum in the measurement-free Boolean X/CX/SWAP/CCX model for these
  fixed disjoint maps: each CCX introduces at most one new nonlinear Boolean
  function modulo the affine subspace. The required output quadratic span
  has dimension equal to the sum of ranks.
* Duplicate geometric directions are collapsed by invertible row/column
  transvections. Sparse descent uses only invertible transvections and
  monotonically reduces matrix population; it is bounded at 2*axis length.
  The eliminated directions retain their dirty physical wires and are
  restored by the inverse frame.
* Existing V1/V2/fanout options are retained; every new option independently
  verifies full exact ANF before selection. Dependency-safe identical
  CNOT cancellation operates only through commuting gates, then repeats
  the ANF certificate. No new qubits or measurements.
* Exact direct refeed of both selected full V3 circuits reaches a plateau
  in this bounded compiler portfolio (unchanged gate counts); no claim
  of total gate global minimality.

## Measured results
| Fixed map | Conventional CCX | Strong CCX | V2=V3 minimum CCX | V2 total | V3 total |
|---|---:|---:|---:|---:|---:|
| 100K primary | 1,268,458 | 42,184 | 10,786 | 482,736 | 412,066 |
| 100K independent heldout | 1,202,942 | 42,062 | 12,142 | 543,704 | 475,532 |
| 10M mixed arithmetic | 123,570,000 | 4,212,300 | 1,146,400 | 51,322,000 | 44,379,900 |

The 10M case is actual 50 primary and 50 heldout 100K template instances at
mutually exclusive physical wire offsets. All ten million wires are both
allocated and used by operations. Only two independently generated matrix
templates are compiled; no claim of ten million independent circuit
discoveries. Every gate of every template instance is literally executed.
The independent direct row oracle uses the original matrix support, not
candidate gates. Each of four arms passed 512 dirty-basis trajectories /
5,120,000,000 output-bit comparisons, including two warmup rounds. Total 3
arrays of 80 MB each initialized and compared. V2 and V3 gate-only medians
121.345 and 98.506 ms; conventional 262.324 and strong 504.832 ms. Native
uint64 parallel basis trajectories are NOT arbitrary coherent statevectors
or hardware/T-depth measurements. Runtime includes literal gate replay
only and excludes loading, initialization, compilation and oracle.

100K native results 1,664 dirty-basis trajectories and 166,400,000 bit
checks/arm/template, all exact. Primary V2 0.899→0.742 ms, heldout
1.234→0.955 ms. Timings are local randomized-order samples, not universal
speed or training gains.

## Reproduction
Parent R1 source and native templates live in sibling
`qos100k/compiler/output` and `qos100k/compiler/native-{primary,heldout}`.
The native binaries can be regenerated there with its native_fixture.py.
```sh
python qos-r2/compiler/benchmark_v3.py primary
python qos-r2/compiler/benchmark_v3.py heldout
python qos-r2/compiler/native_v3_fixture.py
g++ -O3 -std=c++17 qos-r2/compiler/stream_replay.cpp -o qos-r2/compiler/stream_replay
qos-r2/compiler/stream_replay qos-r2/compiler primary 24 1
qos-r2/compiler/stream_replay qos-r2/compiler heldout 24 1
qos-r2/compiler/stream_replay qos-r2/compiler mixed 6 100
python qos-r2/compiler/refeed.py
qos100k/venv/bin/python -m pytest -q qos-r2/compiler/test_optimizer_v3.py
```
Four regression test groups cover 250 random matrices ×3 policies with
ANF and omitted CCX rejection, 80 random full portfolio comparisons,
dependent/commuting cancellation, malformed gates and literal barriers.
Artifacts in output contain immutable canonical hashes, exact proof
records, native counts and digest, plus direct refeed records. Native
fixture binary templates are reproducible and need not be bundled.
