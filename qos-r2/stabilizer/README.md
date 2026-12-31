# R2 stabilizer transfer: balanced fanout and exact readout

This work extends the 100k and 10M GHZ benchmarks, not the generic 100k
backend or arbitrary 10M quantum simulation. All tests are noiseless Clifford
simulation with zero Toffoli. No physical fidelity or quantum speedup claim.

## Exact circuit geometry

Given n wires initially |0>, apply H(0). For each span s=1,2,4,...<n,
apply CX(i,i+s) concurrently for 0<=i<min(s,n-s). Each layer has disjoint
control/target pairs. Inductively, after a layer, all active wires carry the
same coherent root bit, and new targets were zero. Therefore the output is
exactly (|0^n>+|1^n>)/sqrt(2). The number of active wires increases from s
to min(2s,n); there are exactly n-1 CX and ceil(log2 n) pair layers. Explicit
TICKs in balanced text record layers. The chain needs n-1 pair layers.

The graph of all two-wire gates must be connected to create pure GHZ from
product inputs using only one/two-wire unitary gates without preexisting
entanglement or nonlocal resources. Otherwise circuit unitaries factor
across a disconnected graph bipartition, leaving a product state. GHZ has
Schmidt rank two across every nontrivial bipartition when n>1. A connected
graph on n vertices has at least n-1 edges, hence at least n-1 pair gates.
The balanced construction attains this bound. Its pair depth is optimal
within single-root CX fanout: disjoint pairs can at most double the number
of coherent copies per layer. We do not claim unrestricted circuit depth
optimality or logarithmic depth on nearest-neighbor physical hardware;
long-range connectivity/routing can change depth and cost.

For terminal X readout, native MX has exactly the same outcome distribution
as H followed by M. It removes explicit H basis-rotation instructions ONLY
if the interface has native X measurement. It does not remove a physical
basis rotation cost when hardware implements MX via H+M, nor guarantee the
same postmeasurement quantum state. No H cancellation is applied inside
GHZ preparation because it would change the coherent state.

## Exact output handling

R2 retains byte-for-byte identical full bitpacked output under matched seed,
method and circuit. It hashes contiguous matrix bytes without an extra
full output copy. Bounded column tiles use NumPy bitwise_count and exact
OR/AND/XOR reductions, avoiding a full-indexed popcount allocation. The
classical exact GHZ-support route emits and checks all n measurement bits:
Z samples one root bit and repeats it, X samples n-1 independent uniform
bits and sets the last to even parity. This is a compressed exact quantum
state law, not literal gate execution; the X entropy n-1 bits is not reduced
by a blanket compression claim.

The optional temporary-file parser lowers preparation peak RSS by streaming
literal circuit text into a temporary file before parsing. It explicitly
uses disk storage and is auto-deleted. It does not necessarily lower the
overall sampling peak. Text parser remains default.

## Commands

Requires Stim 1.16.0 and NumPy 2.3.5.

```bash
python tree_ghz.py --n 100000 --basis z --shots 8192 --batch 256 --out balanced100k-z.json
python tree_ghz.py --n 100000 --basis x --shots 8192 --batch 256 --out balanced100k-x.json
python tree_ghz.py --n 100000 --basis x --shots 8192 --batch 256 --readout native --out native100k-x.json
python tree_ghz.py --n 10000000 --basis z --shots 64 --batch 8 --out balanced10m-z.json
python tree_ghz.py --n 10000000 --basis x --shots 64 --batch 8 --readout native --out balanced10m-x.json
python tree_ghz.py --n 10000000 --basis x --shots 64 --batch 8 --readout native --builder file --out file10m-x.json
python tree_ghz.py --n 10000000 --basis z --shots 8192 --batch 16 --method exact-ghz-support --out support10m-z.json
python tree_ghz.py --n 10000000 --basis x --shots 8192 --batch 16 --method exact-ghz-support --out support10m-x.json
python -m pytest -q test_tree_ghz.py
```

All benchmarks use fresh seed 20270101. Constraint violation is Z unequal
bits or X odd parity. Zero failures in 8192 independent shots gives
simultaneous 95% upper bound per basis 1-(.025)^(1/8192)=0.0450201297%.
The 64-shot literal 10M tests do not independently establish that bound.
The 8192-shot literal 100k and separate analytical exact-support 10M tests do.

## Results (measured CPU, single runs)

| Workload | Pair-layer geometry | Shots/basis | Error violations | Wall seconds | Peak RSS bytes |
|---|---|---:|---:|---:|---:|
| 100k literal Z chain | 99,999 | 8,192 | 0 | 3.387 | 53,481,472 |
| 100k literal Z balanced | 17 | 8,192 | 0 | 2.997 | 52,736,000 |
| 100k literal X chain | 99,999 | 8,192 | 0 | 3.266 | 54,267,904 |
| 100k literal X balanced H+M | 17 | 8,192 | 0 | 3.283 | 53,530,624 |
| 100k literal X balanced native MX | 17 | 8,192 | 0 | 3.024 | 52,736,000 |
| 10M literal Z balanced | 24 | 64 | 0 | 12.463 | 932,392,960 |
| 10M literal X balanced native MX | 24 | 64 | 0 | 11.287 | 932,319,232 |
| 10M literal X balanced native MX, file parser | 24 | 64 | 0 | 12.227 | 932,274,176 |
| 10M exact-support Z | analytical | 8,192 | 0 | 13.509 | 72,798,208 |
| 10M exact-support X | analytical | 8,192 | 0 | 24.489 | 72,826,880 |

100k Z chain and balanced full-output digests match. 100k balanced rotated
and native X digests match. X chain and balanced use different sampling
orders and digests, but the independent GHZ stabilizer state oracle and
global parity constraint agree. Wall times are measured, not inferred from
depth; no claim that depth automatically accelerates CPU simulation.
The file parser's build peak was 614,096,896→494,436,352 bytes (−19.49%),
with 231,767,595 temporary disk bytes, unchanged full-output and literal
circuit hashes. Sampling peak remained similar.

Matched old/new output handling on 10M exact-support, 1,024 shots each,
identical output digests and complete oracle aggregates:

| Basis | Old seconds | New seconds | Speed | Old RSS | New RSS |
|---|---:|---:|---:|---:|---:|
| Z | 4.630 | 1.811 | 2.556x | 92,282,880 | 72,851,456 |
| X | 6.480 | 3.132 | 2.069x | 92,274,688 | 72,855,552 |

25 independent tests passed, including every width 1..1024 and 100k/10M
symbolic layer audits, full GHZ stabilizer-state expectation tests for small
circuits, same-seed digest/count equivalence, exact text/file parser
equivalence, native terminal MX equivalence and invalid-input refusals.
