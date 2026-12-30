# AXIOM-GEO R9 — dynamic live-quotient geometry

R9 replaces a fixed assignment of one live qubit per nonlinear coordinate
with **exact changing affine coordinate spaces** on the entire finite
Boolean domain. It preserves arbitrary dirty XOR output and coherent
measurement branch phases. It remains a classical compiler experiment, not
a physical quantum advantage or claim of novel mathematics in the literature.

## 1. Mathematical construction

Let S be the exact truth-function span of the currently retained coordinates
(including the affine inputs). Given a functional h on S, a retained chart
K = ker(h) contains the required future control forms. Choose a pivot
coordinate t with h(t)=1. Rebase other h-odd coordinates by XORing t;
the resulting physical coordinates span K. If

    t = L(K) XOR sum_j A_j(K) B_j(K),

where L, A, B are affine functions of the retained coordinates, XOR L
into t, measure t in X basis, reset it, and repay all conditional CZ
phases using A_j and B_j. The measured branch sign is cancelled for every
input, not merely on a simulator sample. All terms are actual gate costs.

In characteristic two, the alternating polar form of the quadratic phase
can be decomposed into independent hyperbolic planes. R9 performs exact
symplectic elimination to replace a long product sum with at most half the
polar rank in products plus an affine residual. This is optimal for the
**given symbolic quadratic phase**; it is not a minimal realization over
all possible truth relations.

The retained space is checked for **quadratic closure** from the affine
inputs. Its closure chart gives a constructive final cleanup sequence,
rather than treating a bit that is not needed immediately as free garbage.
Final-only and selectively relaxed intermediate variants are screened
separately; incomplete cleanup is refused.

A new nonlinear product can also replace an old live coordinate by an
in-place XOR if the future chart stores their sum, with both operands
available in the retained space. An exact quotient right-kernel solve
can try alternative factors instead of the original controls. A product
that is not independently needed by the future is injected directly into
the arbitrary dirty XOR output (conjugated CX fan-out, not a dirty
workspace assumption). Both independent control parities are aligned
onto existing physical wires and unaligned afterward, eliminating the
two permanent scratch parity qubits. Joint phase alignment is used
only when less expensive than independent alignment.

The topological frontier dynamic program minimizes peak forward prefix
rank over every causally valid order of a *fixed* presentation, ignoring
cleanup cost. It is a useful exact forward-space bound, not a global
circuit width bound. Guided chart discovery then searches new constructive
bases of the known 26-dimensional R8 supports, ranking by that frontier
rather than by parity weight alone. Every admitted network still consists
of actual products. No output promise, branch postselection, or omitted
cleanup is allowed.

## 2. Scope and controls

- The source is the actual R51/R52 20-product truth-space extracted
  from the Apache-2.0 public GF64 cubic inverse; R8 provides three
  exact 19-product source networks.
- Fresh equal-budget portfolios compare the 20-product reference and
  the three 19-product sources. Ordering, guided re-entry, direct
  output injection, and conditional closure relaxation have separate
  receipts. The exact branch-coefficient checker rejects dropped phase
  correction and mutated output. Every selected KMB is read back by
  original Kickmix and exercised on all 64 inputs × all 64 dirty
  outputs with four measurement seeds.
- The width score is the local Q²T proxy. Reaction depth, ordinary CX,
  conditional CZ and HMR counts are recorded separately. No physical
  latency or fault-tolerant performance claim follows from the proxy.
- The direct public source-preserving arbitrary-target inverse_six_cubic
  implementation (Syed Asad Ali, Apache-2.0) is measured independently.
  The public 16-qubit compact_inverse_six returns a **clean allocated
  output**, not an arbitrary-target XOR. Other public variants consume
  the source and return measurement transcripts; these are different
  interfaces, not competitors under the dirty XOR contract.
- The public compact_inverse22 GF4096 reciprocal parent is measured
  with its original child and the R9 child, retaining its original
  zero_flag behavior by falling back to the original child if supplied.
  This is actual native compositional integration, covering all 4096
  values, not an extrapolation from a local AND count.
- The immutable R50 public generator archive is
  9fe082e0d22e3b95b802b0c0ba548c6798ebd869cff503446af2fb82ea11148e.
  Original source fingerprints are checked before changes in a copy.
  First trial patches a split-finish entry; the selected production
  path did not use this child, so no static gain is credited.
  A second trial targets the actual deferred reciprocal provider and
  guards the width before allowing the consuming child. It returns
  precisely the old-source tower masks, not a source-preserving oracle
  substituted into an incompatible consuming ABI.
- Complete decoder acceptance remains the R39+ matched score, including
  low-weight behavior and official verifier limitations. No leaderboard
  submission or stage merge is made.

Evidence includes the full raw receipt archive, independent literal
verification, exact KMX/KMB local/parent binaries, and full-decoder raw
artifact hashes. Large complete binaries are not packaged into the Git
repository; scripts and pinned inputs reproduce them.

## 3. Measured local and external results

| Oracle / identical dirty-XOR contract | Qubits | Active CCX | Local Q²T | CX | Conditional CZ | Reaction depth |
|---|---:|---:|---:|---:|---:|---:|
| R8 compact 20-product | 26 | 20 | 13,520 | 294 | 20 | 7 |
| R8 preferred 19-product | 32 | 19 | 19,456 | 329 | 19 | 8 |
| R9 ordered, 20-product | 21 | 20 | 8,820 | 564 | 25 | 11 |
| R9 ordered, 19-product | 21 | 19 | 8,379 | 601 | 36 | 13 |
| R9 final direct-output 20-product | **20** | 20 | **8,000** | **401** | **16** | 11 |
| R9 final 19-product, selected guided chart | 21 | **19** | 8,379 | 561 | 32 | 12 |

R9 surpasses the old 26-qubit reference, and the 19-product candidate
wins the same-width intermediate comparison by 5%. The subsequently
strengthened 20-product direct-output reference remains 4.74% better
on the local Q²T proxy. The 19-product chart is retained on the
CCX/width Pareto frontier, not promoted as a universal local winner.
Extra measurement-dependent phase correction and reaction depth are
real costs.

| Actual public component and replacement | Public Q / T | R9 Q / T | Q²T change | Reaction depth |
|---|---:|---:|---:|---:|
| GF64 arbitrary-target source-preserving XOR | 22 / 20 | **21 / 19** | −13.44% | 4 → 13 |
| GF4096 source-preserving compact_inverse22 | 34 / 65 | **33 / 64** | −7.25% | 6 → 15 |
| GF64 clean allocated-output alternative | 16 / 20 | Different interface | Not comparable | 7 |

The public component and replacement each passed 4,096 cases, including
the full 64-by-64 dirty-target domain for the XOR pair and all 4,096
GF4096 input values for the reciprocal pair. These are native tests.
The GF4096 parent really uses the replacement, not a projected estimate.

Term-level research and verification:
- Two 16,383-hyperplane passes (32,766 charts) at bounded 16,384 left
  directions; 110,743,224 left probes (overlap included). No new better
  support admitted than the previously known preferred 19 chart.
- 3,072 guided constructive basis trials; the second source's exact
  minimum forward rank improved from 10 to 8. Its 44 rank-eight charts
  were all re-fed (264 tested lowerings); none beat 21Q/19 in that panel.
- 1,504 lowering trials across all disclosed portfolios, 1,332 exact
  literal admissions and 172 refusals (the final-only arm is an explicit
  negative result). The 27 selected local KMB receipts total 442,368
  shots including repeat baseline cases, zero value/phase/restoration
  errors. Twenty focused regression tests passed.
- Original Kickmix SHA-256 c66b3216c4029e0cdfd09054306aa0feadf53ab2f50c1164e37f752874e5005e.

## 4. Full-decoder result and precise obstruction

Both complete 889-qubit generator runs completed with child exit 0.
The rebuild wrapper intentionally reports outer return 1 for raw-only
builds because the final retained member was not requested. The raw
KMBs are byte-identical to each other (SHA-256
9f5a01fdbf0ddbb40b4a46f27821f2f4fd11c8f2f71bbf5b64ca19e6c49f963d)
and each has 333,740 static Toffoli-like gates. Original matched official
simulator callbacks: 4,096/4,096 passed, zero phase/value errors,
mean active 333,293.479004, score 786,216,265,192.473. This is the
simulator-core result, not a completed full CLI run. Byte identity
makes the first verified receipt applicable to the second raw build.

The second build observed **191 actual deferred GF64 child calls**
in the selected production provider nested_norm_inverse:
42 calls had 882 allocated qubits, 149 had 883. Thus the entire
889-qubit circuit has only 7 or 6 free qubits at these exact sites.
The verified source-preserving R9 child needs 15 additional wires
when used as a consuming adapter, so the guard correctly refused
all 191 calls. There is no full-decoder gain. R39+ remains the
complete performance benchmark.

This is a sharper target for the next representation: the real
consuming/deferred inverse requires an exact 6-bit in-place mapping
and the returned original-input measurement mask contract,
using no more than six (or seven) additional qubits. The dirty-XOR
contract studied here is a different problem. Without solving the
consuming geometry, moving the local result into DQI cannot improve
the 889-qubit score.

## 5. Reproduction

The generator and component tools are under scripts/research:
axiom_geo_integrate_public_inverse.py, axiom_geo_full_decoder_trial.py,
axiom_geo_deferred_decoder_trial.py. They use the authorized original
Kickmix module and pinned public source archive. The selected complete
raw result and callback receipt are in full-trial.json,
deferred-trial.json and full-core.json. The direct/allocated public oracle
and reciprocal binaries are in integration/. The local source and
candidate KMBs are retained alongside the receipt archive.

Search tools: scripts/native/axiom_geo_hyperplane_closure.cpp (width and
widthprefer modes), scripts/native/axiom_geo_guided_frontier.cpp,
scripts/research/axiom_geo_live_quotient_bench.py, axiom_geo_guided_review.py,
axiom_geo_refined_review.py, axiom_geo_low_frontier_review.py,
axiom_geo_relax_review.py. The initial benchmark uses --quick
--legacy-alignment, ordered comparison uses --quick --ordered,
the final-only control uses --quick --final-only, and the reexpression
panel uses --reexpress. Preserve the plan seeds and source hashes.
Complete receipt rows are in the compressed evidence archive; the
exact selected ordered circuit is independently reproducible from its
stored chart/seed and direct_outputs=False.
