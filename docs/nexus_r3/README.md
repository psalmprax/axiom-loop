# AXIOM-NEXUS R3 — cross-repository geometry, proof custody and routing

R3 uses six disjoint research workers plus a coordinator. Results are scoped
component improvements, not a universal advantage or a full 887Q decoder.
No incumbent or competition submission is changed.

## Reproduction

From the repository root with the five immutable companion checkouts (same
pins as R2), Python 3.12 and pinned research dependencies:

```sh
python -m axiom_loop.nexus.r3_orchestrator --repo-root /path/to/companions --out /path/to/r3-public --profile public --workers 6
```

The public profile runs semantic, partition, geometry, learning, STEM, custody,
and two dependent handoffs (eight studies). The private native point query
requires the separately authorized exact inputs listed in
`axiom_loop/nexus/r3-artifact-pins.json`, Python 3.13 for the pinned native
extension, and an isolated output directory. It is not executed in public CI.

```sh
python -m axiom_loop.nexus.r3_orchestrator --repo-root /path/to/companions --out /path/to/r3-native --profile full --studies 304 --artifacts /path/to/authorized-inputs
```

Public studies have source commitments, accepted parent evidence, output
artifact digests, ledger fencing and independently replayed verification.
The native inputs and old complete decoder are not distributed in this repo.
The public release may be tested with a separate run of the private unit.

## Measured outcomes

- Geometry: two actual pinned GF4096 multiplication tensors improve from
  365→341 and 388→346 CX; dependency depth 139→101 and 147→90; no new
  qubits or CCX, 42 CCX in each, width 36. 1.12M actual optimizer attempts,
  4,384 fresh dirty-target/basis checks, 771 omitted-gate controls, exact
  ANF and independent APEDP verification. No full-decoder timing claim.
- Exact domain-aware rational semantic comparison: 140 fresh cases (81 exact
  equivalent, 50 witnessed differences, 9 safely unresolved), 131 fresh
  R2-refused pairs resolved, two actual historical refusal cases resolved.
  266 independent form and SCIENTIA cross-multiplication checks,
  4,550 exact literal samples and 496 tamper refusals.
- Exact quotient: all 23,538,138,624,000 R2 output-permuted semilinear labels
  proved distinct. The ordered two-input multiplication tensor quotient
  contains 135,297,672,743,013,580,800,000 distinct maps, eliminating
  exactly 4,095-fold scale redundancy. These are analytical counts, not
  individual circuit runs or agents. 100k actual quotient rank roundtrips,
  2,050 full tensor recoveries, 295,200 independent coefficients, 2,050
  corrupted tensor refusals, one million disjoint interval checks.
- Structural route policy: independently frozen 112-case holdout qualifies
  64 with 195 anchors/97 calls, versus R2 fixed 64 with 320/192.
  Exploratory fresh 48-case stress after primary is 36 vs 12 qualified
  (84 vs 148 anchors), zero wrong results, 12 corrupted cases refused.
  Learned portfolio 60/112 loses to structural policy, not promoted.
- STEM: expanded proposal prior recovers 24/24 admitted exact laws versus
  R2 10/24 in the disclosed development panel. Independent post-development
  heldout 16/16 versus R2 4/16. Separate known-law range challenge 24/24 vs
  0/24. Unchanged R2 noisy cubic remains unadmitted (5 replication failures);
  no physical calibration or inference claim.
- Threshold custody: explicit external anchor, 2-of-3 locally generated test
  roots, two epochs and four revoked/rotated role keys; actual pinned R1
  pipeline reused, 36 role signatures, four root signatures, 16 negative
  controls; eight concurrent local writers give one winner/seven refusals.
  Caller-preserved external checkpoints protect against rollback; no
  institutional identity or distributed consensus claim.
- Native: width 887 per one-point query, 8,624 signed lanes zero observed
  discrepancies, 384 independently validated support products, 48 root
  positives and omission detections. Direct diagnostic scan costs >11M
  T-like gates, refused as competitive. Conditional head retirement checked
  on 1,536 real recurrence steps and 51 singular collision controls;
  synthesis of full closing remains unresolved.

See individual study docs and executable receipts. Test data are synthetic or
pinned research fixtures; the results do not prove physical quantum advantage,
general absolute shtuka mathematics, or LLM superiority.
