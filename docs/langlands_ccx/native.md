# Exact affine and dual-frame CCX reduction search (negative complete-decoder result)

This track searches the already Clifford-reduced complete 889Q Cost52 and
Cost58 candidates. It does not change either complete circuit. The available
raw complete streams are 49,659,995 and 49,659,761 instructions respectively;
the prior R39+ GEO Swarm100 raw stream was later restored and hash-verified. No new official score is inferred.

## Mathematical transport

A boolean reversible quadratic update has form
`x -> x + v l(x) r(x)` for dual affine covectors l,r and displacement v in
their common kernel. Under invertible affine chart L, transport v covariantly
by L and l,r contravariantly by L^-1; translations act on their offsets.
This is the concrete linear/dual-coordinate identity used here (not an
application of a proven general Langlands correspondence).

CCX(a,b,t) and identical transported product on same target cancel. If
transported target displacement differs, a shared product can be applied
on one pivot and fanned across its displacement using a dirty-safe CNOT
conjugation. If one affine factor is shared, combine the other by XOR.
Cubic phase products similarly admit dual-covector fusion. A CCX and CCZ
sharing a control product can fuse by conjugating the CCX with CZ on the
target and the additional phase wire: CZ(t,u) CCX(a,b,t) CZ(t,u) =
CCX(a,b,t) CCZ(a,b,u) on all dirty basis inputs. Finally, a transported
CCX immediately preceding HMR of its target becomes a guarded CZ or
quadratic phase polynomial after HMR; the measurement outcome controls
the phase repayment.

Scanners consider only conservative commuting operations, discard candidates
at unsupported barriers, bound pending pools at 128 and distance at 200,000,
and require common condition scope. Unknown nested branches permit crossing
only when both branches commute. These scans are not mathematical lower
bounds on the circuit's attainable nonlinear count. The symbolic relation
scan maintains exact XOR sets of abstract atoms, canonical products, clean
initial ancillae, and branch-local snapshots; truncation and unknown branch
joins introduce fresh unconstrained atoms. No simplification was found.

## Independent positive controls

`controls.py` executes six exact dirty-input local identities with the
original pinned native simulator and both HMR seeds: 128 basis assignments per
case and seed, for 1,536 matched lanes per arm (3,072 executions). All value,
phase and relevant classical-bit arrays match. Cancellation removes two
T-like gates; each other identity removes one. Each scanner independently
finds its expected positive control. These are native **synthetic controls**,
not evidence of savings on the complete decoder.

The full-circuit scans found no valid complete-decoder rewrite, including
the enhanced same-product fanout, mixed CCX/CCZ, guarded HMR phase sinks,
and bounded exact relation tracking. Keep incumbent(s) unchanged. Further
progress should look for higher-level nonlinear arithmetic factorization,
rather than treating another scan of the same low-level patterns as a
breakthrough.

Follow-up partial HMR transport crossed 770 valid partial sinks on Cost58 and 21,453 on R39+ GEO without admitting a complete nonlinear saving. Positive control: CCX(a,b,t), CX(t,u), HMR(t,b0), CCX(a,b,u) equals CX(t,u), HMR(t,b0), CZ(a,b) if b0. Verified on arbitrary dirty t,u and signed phases, with a separate native test. The additional scanner and exact projected receipts are included. A separate literal Fredkin scan over all three native binaries found zero contiguous three-CCX controlled-swap patterns, so the bank improvement does not transplant directly into these already-optimized streams.
