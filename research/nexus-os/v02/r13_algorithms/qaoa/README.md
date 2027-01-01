# R13 QAOA complement/angle orbit quotient

R12 baseline SHA256 70764de0c04861f0ed066e002351580da02060837b6934b550903cac0c900173.
R13 challenger SHA256 f90d1a4898a3ad06dfce3a349845cff2ce71dd92bf543ee1957df36eb943c287.

API: `pub fn qaoa_opt(args:&[u32])->Result<([i64;16],usize),u32>`.
Exactly same R12 domain, schema, error codes, tie tolerance1e-12, and
fixed 1e9 rounding. Args [n_vertices, lexicographic undirected edge mask],
n2..6, nonempty simple graph. Result length12:
[n, edges, gamma index, beta index, expected cut×1e9, exact maxcut,
optimum-cut probability×1e9, approximation ratio×1e9, uniform cut×1e9,
most probable bitstring, its probability×1e9, total mass×1e9].
No quantum speed or general superiority claim.

## Exact structure
Let P=X^{⊗n} be bit complement. MaxCut cost C(z)=C(~z), hence P commutes
with U_C=exp(-iγ C). P also commutes with U_B=exp(-iβΣX). Initial plus state
is a +1 eigenvector of P. Therefore every intermediate exact amplitude is
equal in pairs ψ(z)=ψ(~z). Represent only assignments with bit n−1 zero.
Each lower-wire X flips its ordinary bit; highest-wire X becomes complement
of all lower bits. Use explicit two-element mixer updates on each resulting
pair; exact probability of each full pair is reconstructed from one
amplitude. No approximation or discarded amplitude.

U_B(β+π/2)=(-i)^n P U_B(β). On +1 eigenstates of P this is global phase,
so all probabilities are periodic in β with period π/2 (grid index mod4).
Initial state and C,X matrices are real. Conjugation of the exact state maps
(γ,β)→(-γ,-β), preserving all probabilities. On indices g∈Z16,b∈Z4,
involution (g,b)→(-g,-b) has 4 fixed points; hence (64+4)/2=34 orbits.
Choose lexicographically earliest representative, preserving original
tie behavior. These are all original grid points' probabilities, not a
heuristic optimizer or a smaller approximate search. Reuse shared cost
phase across beta for each g≤8. For diagnostic full grid, representative
probabilities are expanded to original bit ordering.

## Operation counts
R12 computes 128 grid points plus selected point replay, full 2^n states.
R13 computes 34 points, stores half states, reuses best probabilities.
Mixer pair updates:
R12 129 n 2^(n−1), R13 34 n 2^(n−2), reduction 86.82% (34/(2·129)).
For n=6: 24,768 → 3,264 updates. Cost phase values:
R12 129·2^n, R13 9·2^(n−1), reduction96.51%.
Both exact mathematical structures; finite precision f64 matches fixed
reported receipts in tested domain.

## Validation
- Exhausted every supported nonempty graph mask (33,861 total across n2..6):
  every complete tuple and length bit-exact vs original R12 native source,
  digest a9fc8494ce0c1f4b. Baseline and optimized probability vectors also
  exactly match for every angle on four representative graphs, 11,776 values.
- Independent dense Kronecker oracle with a fresh seed and 47 graphs,
  full6,016 grid objectives,891 actual probability points,22,048 values,
  max absolute error9.99e−16; all integer receipt fields exact; 10 negatives.
- Native host and freestanding no_std x86_64 builds with -D warnings passed.
- Repeated native warm benchmark: 916 matched graphs/round,11 rounds with
  order alternated. Median98.028→9.606ms (10.205×). Full output digest
  preserved across every timed run. Timed cost includes algorithm call,
  result assembly and matched digest; graph list prepared outside timing.
- Cold subprocess benchmark 120 matched n6 graphs,240 total processes;
  median native invocation+process+capture1.238→1.143ms (1.083×).
  Startup dominates. No platform-independent latency guarantee.

Build and reproduce:
```sh
rustc --edition=2021 -O -D warnings host.rs -o qaoa-opt
rustc --edition=2021 -O -D warnings compare.rs -o compare
./compare
rustc --edition=2021 --target x86_64-unknown-none --crate-type rlib -C opt-level=s -D warnings no_std.rs -o qaoa-opt-guest.rlib
python independent_reference.py --host qaoa-opt --out independent-receipt.json
```

All constraints remain R12's: p=1; max6 wires, unweighted simple graphs,
fixed angle grid, no physical QPU, no universal MaxCut approximation or
hardware-noise guarantee. Analytic symmetry theorem applies to this
complement-invariant objective/initial state, not arbitrary QAOA objective
or initial state.
