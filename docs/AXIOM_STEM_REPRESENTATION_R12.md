# AXIOM-STEM R12 — all-field amplitude geometry and native integration

## Decision
The full U* decoder was actually integrated and emitted. It remains experimental and fails the required full-domain release gate. R39+ remains the complete decoder benchmark; R9 remains the default speed model. R12's optional accuracy model improves all five pooled panels but uses more time. No stage or competition submission changed.

### Complete decoder results (matched official simulator core, 4,096 shots)
| Circuit | Qubits | Static T-like | Literal instructions | Restoration errors | Exclusive phase errors | Score |
|---|---:|---:|---:|---:|---:|---:|
| R39+ |900|317207|163877475|0|0|762519716997.3185|
| R13 |889|334768|57372776|0|0|788449095741.254|
| R12 U* b=1 |890|334497|58511372|3584|0|not admitted|

The 4,096 exact official draws were independently replayed row-by-row. All 512 weight34/35 inputs passed phase and restoration; all 3,584 weight22–33 failed restoration. No mask/ancilla errors in the official panel; low raw-phase mismatches 1,726, distinct from exclusive phase errors. A separate 510-case panel: 366 failures each of two seeds, all 306 nonempty low-weight and 60 earlier-refused high-weight inputs failed; all 138 admitted high-weight and six zero inputs passed. A pre-admitted high-weight panel of 486/546 per seed passed exactly, including 144 shifted zero-root lanes per seed. Refused lanes are not hidden.

Core cause: lower weights exhaust the rational recurrence before 34 fixed pivots; existing last-q division by zero invalidates carry, old flags cannot be assumed zero, and unguarded closing may lose the head. Native full source, prefix/phase tests, width evidence, all failure rows and exact reconstruction scripts are included. The full-scan mask/gauge implementation independently passes 37,056,384 coefficient checks, 832 signed native shots in seven scan configurations, and 622,592 additional exhaustive signed phase-cell lanes. No claim that these component successes repair the full circuit.

## Mathematical results
- Adaptive U* exact host reconstruction: 491/491 including earlier-pivot repairs and 12 forced all-double transition witnesses; 154 independent linear checks. Independent audit 173/173, 3,884 selected heads; no fixed-order deadlock within legal proof scope.
- Degree70 all-field U** Euclidean reference + independent recurrence: 932/932 legal, 229 shifted zero-root, 72/72 invalid rejected.
- Variable-degree Laurent packing: 1,005/1,005 legal, 630 forced order tests across all possible 1..35 initial orders, 752 shifted zero roots, 60 invalid rejected. The self-delimiting 70-word layout stores quotient degrees implicitly. A local reciprocal selector can erase itself in principle because its first nonzero index is invariant; actual full variable-degree circuit not yet emitted.
- Low-weight squarefree common-factor padding: independent 165 full-field root scans and 3,684 exact amplitude recovery checks, fixed degree35, no false physical root except excluded sentinel for odd gap, exact unpadding. Padding factors coprime to true locator, U*, and official finish M. Does not itself fix flag and head cleanup.
- First-pivot coverage: any 34 shifts with distinct b²+b guarantee a first-good chart; exact stronger fixed set b=0,2,...,62 (32 shifts) guaranteed by rank64 coefficient certificate. At least18 fixed shifts necessary. This does not imply all-order regularity or a cheap coherent selector.
- GF8 paired shared-scalar multiplication has exact binary bilinear rank12 (rank11 impossible). Independent full source zero-mask guard candidate compiles but is redundant with existing provider guard: no active T savings, +64,416 literal instructions. Reject.

## Real native reciprocal building block
For normalized GF4096 unit series length70, all candidates use same 828 data qubits, zero extra helper qubits. Ordinary factorization 97,104 CCX/1,291,286 CX/1,389,218 ops. Frobenius scalar factorization 77,946 CCX and 1,219,528 ops, improves both. Dyadic tensor contractions + rank42 one-word diagonal + recursive interval DP reach 33,516 CCX, 65.48% reduction from factorization, but 3,917,707 CX and 3,952,051 ops (~2.85x operations). This is a genuine executed normalized reciprocal component, not a full decoder acceleration; alternatives form a Pareto portfolio. Native signed data, exact word inverses and independent polynomial basis checks preserved. Nonunit scaling, adaptive selector and full closing still need native integration.

## Actual hybrid LLM validation
| Panel | R9 hits | R12 hits | Words |
|---|---:|---:|---:|
| Frozen test |8025|8095|10560|
| Frozen stress |2396|2448|3520|
| R10 fresh |3621|3720|5280|
| R11 fresh |3696|3738|5280|
| New R12 blind |3579|3692|5280|

New blind accuracy67.78%→69.92%; prediction loss 0.675632→0.649390. All22 actual model records, 20 distinct weights, 3,111,680 route and 1,914,880 posterior entries independently replayed, 2,464 earlier hashes, 440 negative shift controls. Training/calibration-only frozen gates, equal-parameter classical and amplitude controls, no test-selected policy. Classical-only and pure-amplitude modes sometimes outperform selected policy on heldout, and individual arms regress; no universal or physical quantum advantage. R12 pooled accuracy improved with 1.44–1.83x inference time; optional accuracy research model, R9 default. Exact raw probabilities in separate compressed archive, compact predictions, timings and hash manifest here.

## Reproducibility
Unpack archive as shtuka-r12 next to prior R11 and original authorized/pinned verifier inputs. See component proofs and source dependencies. The huge native raw circuit is delivered separately, SHA a4b7951971eb5c7b5b5b247a5cfa57dc02462141c038657269c174ded0f075df (495,691,458 bytes); compressed SHA 6d2fd8ed1ff7515de0f32bc59af81a791599773001201158b5a2e595bb86b6b9. All source, signed receipts and tests hashed; actual release decision gate/admit.py refuses promotion, no invented score for a failed circuit. R12 is scoped research, not a new complete-decoder benchmark or proved absolute shtuka theorem.

Additional all-weight canonical padded ratio reference: 144/144 independent tests across weights0–35, 35 shifted-zero roots, 136 negative numerator controls rejected; 70-word (840-bit) representation, exact inverse without a stored weight. This is an algebraic interface, not a new fully coherent native binary. A separate experimental low-terminal guarded 894Q-cap build was started; its eventual result is separate from the completed R12 candidate.
