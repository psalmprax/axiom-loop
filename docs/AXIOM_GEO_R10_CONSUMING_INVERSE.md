# AXIOM-GEO R10 — exact narrow consuming inverse

**Scope:** the actual full decoder's deferred GF64 inverse contract,
not the source-preserving dirty-target XOR contract from R9.
The 889-wire public raw generator calls this inverse with just six or
seven spare qubits. The consuming child must update its six inputs
in place and return two three-bit classical masks in the caller's
original GF64 quadratic-tower coordinates.

## 1. Independent swarm and verified transfer

Six parallel investigations explored restricted-field multiplication,
norm inverse synthesis, alternative GF4 towers, consuming phase charts,
frontier-guided search, and independent verification. Their source,
receipts, and negative controls are preserved in the swarm evidence
bundle. No universal mathematical lower bound is claimed.

The consuming-team review uncovered the public ThemBones A14
all-input 20-Toffoli / 12-live-qubit consuming plan. Original plan
and arithmetic are credited to the Apache-2.0 ThemBones generator
distribution and its upstream Syed Asad Ali arithmetic contributions;
the adapter and independent ABI verification are AXIOM work, not
a claim that the 20-T plan was newly invented here.

The adaptation emits the public plan's exact phase transcript, converts
the polynomial entry mask to the actual nested-norm caller's tower
coordinates, and removes reset opcodes only from known-clean scratch
targets. An additional literal emitter produces byte-identical native
child and parent binaries from the verified KMX. It accepts no extra
scratch beyond six and preserves the exact caller interface.

| Actual native local component | Original selected provider | R10 transferred plan | Result |
|---|---:|---:|---|
| Consuming GF64 inverse | 12Q / 21 T | **12Q / 20 T** | −4.762% T |
| Unchanged deferred GF4096 parent | 24Q / 66 T | **24Q / 65 T** | −1.515% T |
| GF64 reaction depth | 6 | 15 | Regression |
| GF4096 reaction depth | 8 | 17 | Regression |

Each of the independent positive harness runs covers all 64 child
inputs and all 4,096 parent inputs at four seeds (16,640 shots).
Both have zero value, scratch and phase errors. An independent binary
readback verifier also checks the exact coefficient of every HMR bit
against the owed original entry-mask phase, proving all 2^12 and
2^30 formal measurement branches, respectively, without enumerating
them as simulator samples. Nine independent verification controls
passed, including wrong mask, missing correction and nonzero reset.

An exact physical-affine optimization of 24 contiguous runs reduces
CX-equivalent affine cost including X from 504 to 373 (25.99%),
with no T change (20), qubit change (12) or depth change (15).
The actual child CX/SWAP counts change 212/96 to 153/72. The same
independent child/parent native and symbolic checks pass. This is
a real Clifford-overhead improvement on the transferred plan, not
a claim that its full latency beats the original 21-T provider.

## 2. Mathematical search and obstructions

| Investigation | Scope and actual outcome |
|---|---|
| GF8 inverse-norm hyperplanes | 28 distinct transformed source supports, 1,764 charts, 1,743,537 exact kernel probes; all retained 9 products. |
| Independent inverse-norm nonlinear search | 12,515,000 proposals / 55,839,031 exact product probes; mixed-prefix 130,000 proposals / 61,534,867 probes; no 8-product candidate. SMT timeout was inconclusive. |
| Norm-materializing architecture | Seven nonzero norm output combinations have polar rank6; a 5-product norm would induce an impossible binary [5,3,>=3] linear code. Six quadratic products required. Three independent quartic output directions require three later products. 9 is optimal within this specific norm-first architecture. |
| Restricted half-word multiply | Each actual half has 36 possible (a,invnorm) input pairs, all 64 underlying field inputs respected. Independent exact sequential XOR/AND search rules out ≤5 products: 35 first-atom symmetry representatives, 280,035 second-gate pairs, 80,875 distinct supports, 99,225,376 exact kernel patterns; no admissible circuit. Six exact baseline products suffice. |
| Independent in-place half graph | Both half domains: 1,085 exact first-step and 900,046 exact second-step states on each side, shared-hyperplane adjacency tested; no ≤5 in-place scalar-preserving affine-frame path. |
| GF8 controlled transvection family | Exact MITM over 147 affine predicate transvections, 1,413,006 depth-three states each direction; no ≤6 family-wide word. This is a different restricted family, not a universal inverse bound. |
| Joint separable shared-scalar multiplication | Exact required rank12 even on valid domain; 12,376 multiplicity vectors, 83,349 dual factor-pair checks. Covers free affine correction and separable affine factors, not arbitrary nonseparable or sequential circuits. |
| General joint reassembly | 43,435 product atoms, 5,089 nontrivial one-external support extensions, 13,572,363 codimension-two tests; no ≤11. Independent multi-support walks another 442,851 exploratory tests, no improvement. 86,436 valid GL2(GF8) joint field chart pairs all rank12. |
| Consuming chart geometry | 36,437 independent valid generated networks across five supports; best 19-AND consuming forward frontier13, not12. All 20 saved networks verified all64. Frontier is a fixed-presentation affine-retention bound, not general circuit width. |
| GF4 cubic tower | 8 affine quadratic products necessary for the adjugate in the screened model; 16,383 first-factor masks exclude replacing the three cubic norm products by two in the fixed prefix. Terminal 13Q representation exists but 311 exact direct scheduling states give no valid schedule. |
| Native affine bridge | Exact bounded bridge search across actual original 21-T native circuit found no shorter admissible macro; direct per-CCX affine redundancy audit also found zero. |

These results rule out repeating the earlier isolated-product and
fixed-support routes as if their independent negative results were
not known. The 20-T transfer uses a different consuming representation
with interleaved nonlinear products and transcript-aware retirement,
not simply fewer terms in the conventional GF8 decomposition.

## 3. Evidence and source attribution

Raw prior source archive SHA-256:
9fe082e0d22e3b95b802b0c0ba548c6798ebd869cff503446af2fb82ea11148e.
Public A14 plan SHA-256:
4f01021f90f32cd6f7f1f5dd4ed3b0d2febc3490f75cdb65da945f3564b14fb6.

Public license and NOTICE are preserved in the swarm consuming folder.
The original authorized Kickmix SHA-256 is
c66b3216c4029e0cdfd09054306aa0feadf53ab2f50c1164e37f752874e5005e.

Full decoder rebuild uses the actual selected nested_norm_inverse hook
inside the copied pinned public generator. The replacement's scratch
guard is evaluated at every call; all admitted calls retain the
original deferred phase return contract. The original source archive,
competition submission, R39+ benchmark, and stage branch are untouched.

## 4. New AXIOM phase refitting on the transferred plan

The first transferred public plan had excessive phase overhead. A further
independent swarm found that three costly retirement phases can be expressed
as affine functions of the live coordinates **plus the original input
linear debt** on the exact reachable truth domain. Instead of paying all
quadratic terms locally, the correct old-input character is returned in the
same deferred transcript, with no nonlinear compensation omitted.

Exact enumeration of the affine-quadratic witness cosets for the eleven
post-prefix retirement stages certifies the minimum number of products
for each fixed retained frame: [0,0,0,3,0,1,0,0,1,3,3] = 11.
The twelfth conditional CZ is the prefix raw retirement. Kernel dimensions
are at most nine, so the exact witness-coset screen uses at most 512
members per retirement. This proves fixed-frame phase optimality,
not global consuming inverse optimality.

Virtual wire relabeling and exact affine cancellation reduce the
unnecessary physical SWAPs. The final root affine-run pass separately
proves every contiguous physical affine map while regarding all
CCX, HMR, classical writes and phase operations as barriers.

| Actual GF64 consuming child | Qubits | T | CX | SWAP | Conditional CZ | Conditional Z | Reaction depth |
|---|---:|---:|---:|---:|---:|---:|---:|
| Original production | 12 | 21 | 120 | 18 | 10 | 9 | 6 |
| Imported public plan, ABI adapter | 12 | 20 | 212 | 96 | 123 | 39 | 15 |
| Refitted phase + virtual relabel | 12 | 20 | 250 | 4 | 12 | 0 | 8 |
| Refitted + exact affine runs | 12 | 20 | 219 | 12 | 12 | 0 | 8 |

The phase-refit multiplicative cost stays 20, and its conditional CZ
count falls 90.24% compared with the transplanted plan; the depth falls
15 to 8. The refitted GF4096 parent is 24Q/65T with reaction depth10
(compared with original 24Q/66T/depth8 and transplanted depth17).
All native and symbolic checks were repeated at both child and parent.
The final affine-run re-emission further lowers weighted affine cost
266 to 259 vs the virtual-relabel version. The original 21T implementation
still has fewer Clifford operations and lower reaction depth:
the candidate is a verified nonlinear-cost/phase improvement, not
universal superiority under every hardware objective.

The refitting and exact phase-coset minimum are new AXIOM work on
top of the attributed public plan. They are distinct from the original
plan's 20-T transfer.

## 5. Production zero-test hook

The first full build admitted 144 calls before failing the existing
norm_zero_payment.at_inverse assertion (calls == 1). The actual
closing path temporarily intercepts inverse_three to pay live zero-test
phase debt. A standalone literal 20-T inverse must not silently bypass
this interception even if it is locally signed-correct.

The hook-safe full integration therefore captures the original
inverse_three function identity at installation and uses the original
child whenever that function is temporarily intercepted. The
assertion and all original payment logic remain untouched. This
is a fail-closed ABI guard, not a bypass.

The next optimization was independently tested at the component
level: the source-level phase-refitted public20 prefix can dispatch
the actual intercepted inverse_three on its correctly represented
norm word. Under the unfused public hook, original 12Q/22T becomes
12Q/21T, with all 64 input values × 2 zero-test debt values × 4
measurement seeds (512 shots per arm), zero errors and the original
hook assertion passing. The full integration conservatively uses
fallback at intercepted calls; this promising component variant is
not claimed as integrated.

## 6. Full 889-qubit decoder, matched official simulator-core

**Actual hook-safe raw build succeeded.** At the original provider
nested_norm_inverse, 182 of 191 consuming-child calls were replaced;
nine were deliberately retained to preserve the zero-test interception.
There were no width-guard refusals. Original caller/payment assertions
(and the 49/158 reciprocal handoff census) passed; no assertion removed.

| Complete decoder | R9 matched raw | R10 hook-safe raw |
|---|---:|---:|
| Qubits | 889 | 889 |
| Static Toffoli-like gates | 333,740 | **333,558** |
| Mean matched active T | 333,293.479004 | **333,112.023682** |
| Matched simulator core shots | 4,096 | 4,096 |
| Value / phase errors | 0 / 0 | 0 / 0 |
| Local matched score | 786,216,265,192.473 | **785,788,224,637.352** |
| Instructions | 58,413,407 | 58,434,519 |

Score improves 0.05444% over the complete R9 raw comparator. The
raw static reduction of 182 equals the number of admitted calls;
the raw instruction count increases by 21,112. The R39+ complete
reference score 762,519,716,997.319 remains stronger. This is
a real circuit-level incremental win at equal width, not global
superiority. Full reaction depth not reported; the original callback
core was completed, not an unmodified official CLI or leaderboard run.

An independent fixed 192-case weight-stratified stress panel
also ran. Baseline and R10 have identical restoration-error,
syndrome Hamming-difference, and scratch-junk vectors;
80 pre-existing restoration failures remain, zero new or fixed.
Raw observed phase mismatches are 42 vs 41; HMR streams differ,
and exclusive phase errors remain zero. Mean T on this panel
316699.588542 → 316523.156250. This does not establish a correct
full-domain decoder.

A complete R10 raw KMB is reproducible with
scripts/research/axiom_geo_public20_full_trial.py and
the committed public20/refit-affine-gf64.kmx candidate.
The raw hash is
085f424a0cc3f2e4def1fd818d74b0ab105c9ad3e09921665429fa31d6c534ea.
A gzip copy is independently decompressed and verified against this
raw hash. Local verified binaries are committed directly; the
large complete decoder binary is distributed separately.

**Next mathematical priority:** the remaining major opportunity is
the consuming representation spanning the repeated key extraction
and return stage. The narrow inverse result removes a real blocker,
but even eliminating every remaining inverse-child cost cannot close
the R39+ score gap by itself. Pursue collective extraction structure
and low-weight restoration defects rather than repeat a proven
six-product half-multiplier lower bound or claim universal speed.
