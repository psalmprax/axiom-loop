# Circuit-level QEC extension

Campaign: `6fa10691fe752b40795db1d7ead602083f68a7482a00b4fe6475e68b9015d116`.
The original R3 10M certificate is strictly an independent graphlike
phenomenological memory model with ideal gates/reset and separate X/Z union
bounds. We reproduce its *circuit* exactly for d13 and independently sample
weighted MWPM; we do not claim identical randomized-cardinality decoder.
The counterfactual full circuit-noise model is separately evaluated, never
promoted against the R3 bound under an incompatible noise contract.

## Explicit circuit model

Stim 1.16.0 generated rotated surface memory, d rounds, separate X/Z. Each
H or CX has independent depolarizing noise immediately afterward, with total
fault probability 1/1000; CX has the 15 mutually exclusive nonidentity
two-wire Pauli alternatives. Reset and readout each flip in the appropriate
basis at 1/1000. At each TICK, each live physical wire not operated on in that
slot receives independent single-wire depolarization at 1/1000. Numeric
index holes are never treated as wires. No additional round data error is
inserted in this explicit idle model. No correlated errors across distinct
locations, leakage, coherent errors or hardware calibration; same-CX joint
Pauli outcomes and multi-detector syndromes are modeled. The noiseless
circuit is verified unchanged.

Matched ordinary MWPM and correlation-aware MWPM (PyMatching 2.4.0) use
exactly the same sampled detector/observable records. One-sided exact
Clopper–Pearson upper limits and paired exact conditional binomial tests
are reported. Initial/confirmation panel alpha is explicitly recorded;
summary uses more conservative familywide alpha across all 50 measured
arms (0.001 each) and 28 paired tests (0.05/28). These samples characterize
one encoded memory block under the synthetic model, not ten million.

## Confirmation results (independent seeds)

| Distance | Basis | Shots | Ordinary failures | Correlation-aware failures | Global upper (candidate) |
|---|---|---:|---:|---:|---:|
| 5 | X | 1,000,000 | 511 | 338 | 0.039875% |
| 5 | Z | 1,000,000 | 510 | 335 | 0.039549% |
| 7 | X | 500,000 | 42 | 13 | 0.005689% |
| 7 | Z | 500,000 | 51 | 19 | 0.007340% |
| 13 | X | 200,000 | 0 | 0 | 0.003454% |
| 13 | Z | 200,000 | 0 | 0 | 0.003454% |

Both d5 and d7 paired improvements are significant in both bases even under
global familywise correction. The per-memory limit is met at d5 under this
specific model. It is not a joint 10M result. At d13 zero observed failures
still gives a 10M union bound of 1 from finite samples; even 200k cannot
resolve 2.5e-11 per-block-per-basis probability. At summary alpha, more than
276 billion zero-failure shots per basis would be needed. The circuit-level
raw DEM has 30,253 mechanisms with >2 detector endpoints at d13, compared to
zero in the exact R3 phenomenological graph; the old graph proof cannot
be directly transferred. Decomposed graphlike distance is explicitly not
a proof of full circuit fault-distance lower bound.

## Exact categorical fault census and GTC transfer

For each d3 basis, actually inject every one of 1,694 categorical single
Pauli alternatives at its physical circuit location, twice, and compare
independently to Stim location explanations. Enumerate 1,425,871 pairs of
distinct locations, using exact XOR of Clifford detector signatures and
rational probabilities, never combine two alternative outcomes of the
same channel. Ordinary MWPM has zero single failures; correlated MWPM
has four X/eight Z single-alternative failures. This disproves universal
decoder superiority. Higher distances 5,7,9,13 have zero failures in
all nonzero single-fault explanation signatures for both decoders, and
32 deterministic injection controls per configuration independently match.

For d3, derive an exact integer conditional MAP decoder over 0/1/2
physical fault locations. The common probability factor is
p^2(1-p)^(L-2)/225 with p=0.001. The no-fault term contributes 225*999^2,
each single contributes 999*225/domain, each double contributes
225/(domain_i*domain_j). All terms are exact integers, including
zero-signature faults. Compile the actual AXIOM-GTC pinned
CategoricalOrderDecoder order2 source from stage eed94a20, which uses
nonzero-signature paths. On all 13,820 X and 13,051 Z syndrome choices
its decisions exactly match independent integer physical-order MAP,
including zero failures for all single alternatives. This agreement is
a measured finite-case fact, not a general equivalence theorem.

Fresh one million full-noise shots per basis, fallback to correlated
matching for unsupported syndromes:

| Basis | Ordinary | Correlated | GTC order2 / integer order2 |
|---|---:|---:|---:|
| X | 2,318 | 2,256 | 1,837 |
| Z | 2,279 | 2,587 | 1,831 |

Both GTC and independent integer table predictions are byte-identical.
Paired improvement over ordinary MWPM is significant (p<1e-44 each).
The per-memory upper remains about 0.2%, above the target. For d5,
experimental GTC order2 (200k fresh/basis) reduced correlated failures
75→73 and 57→53, but nonsignificant with ~13.5% fallback and added runtime.
Retain correlated as d5/d7 default, not GTC for all distances.

The full corpus consists of 6,960,000 actual distinct shots and separate
deterministic fault-census operations. No fictitious simulated 10M block
joint-failure trials. No hardware QEC or physical gate noise guarantee.

## Run

Pinned Stim1.16.0, PyMatching2.4.0, NumPy2.3.5, SciPy; actual GTC checkout
at qos-nexus/repos/axiom-gtc must have specified commit/source hashes, and
C++ compiler available. Run from this directory:

```bash
python circuit_noise.py --indices 0 2 3 4 5 6 --out x-panel.json
python circuit_noise.py --indices 1 7 8 9 10 11 --out z-panel.json
python confirm.py --basis x --out confirm-x.json
python confirm.py --basis z --out confirm-z.json
python fault_census.py --basis x --out census-x.json
python fault_census.py --basis z --out census-z.json
python order2_adapter.py --basis x --catalogue census-x.json --out order2-x.json
python order2_adapter.py --basis z --catalogue census-z.json --out order2-z.json
python higher_single.py --out higher-single.json
python gtc_higher.py --basis x --out gtc-d5-x.json
python gtc_higher.py --basis z --out gtc-d5-z.json
python -m pytest -q test_circuit_noise.py > tests.log
python summarize.py
```
Fourteen test groups passed. The source and raw receipt hashes are in
summary.json, bound to the exact campaign problem and frozen R3 evidence.
