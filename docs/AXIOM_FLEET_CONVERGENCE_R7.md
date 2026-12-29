# AXIOM fleet: five independent proof-gated optimization loops

All five existing research review branches were updated with tested
repository-specific convergence loops. No new PRs, no stage merge, competition
submission, model-score promotion or assertion of universal superiority.
The shared supervisor independently recomputes each recorded descent chain,
checks immutable evidence hashes, typed before/after metrics and guard
conditions, and runs an explicit pinned-repository command plan in parallel.
The repository-specific verifiers remain authoritative; a receipt audit is not
a substitute for mathematical proof, scientific validation or calibration.

| Repository | Frozen objective | Baseline | Accepted result | Outcome |
|---|---|---:|---:|---|
| AXIOM-GTC | R46 runtime-mask projector CCX | 84 | 84 | retained |
| SCIENTIA-X | 280 archived B64 occurrence instructions, R28 incumbent | 771 | 747 | −3.11% |
| AXIOM-LOOP | independent exact-probe policy, untouched holdout candidate executions | 370,924 | 196,942 | −46.91% |
| APEDP | like-for-like distinct arithmetic/function DAG operations, 247 archived equations | 1,947 | 1,874 | −3.75% |
| MAG-GRAV | generic ordinary 2D certificate replay products | 516 | 499 | −3.29% |

## Scope and evidence

- **GTC**: actual GF(4096) rank-one support search checked all 4,095 left directions and 49 complete right kernels; seven disjoint dependencies prove rank 42 minimal within that fixed span. Both actual 889-wire generic extractor paths retain 187,362 CCX, zero phase/restoration errors on 16 fresh full-weight cases. Redundant control rank 8 → 6. The complete-decoder R39+ benchmark is separate. Seven tests passed. A supplementary root-level Boolean scaffold omission search re-fed the actual 20-AND GF(64) inverse using exact right kernels across two complete omission passes; 1,770,000 bounded left probes in the wider run, final 20 AND, all 64 scalar inverse values verified, mutation rejected, redundant control 2 → 1. This is not a new reversible CCX or full-decoder gain.
- **SCIENTIA-X**: 16 accepted exact rewrites on 14 structural groups (17 occurrences improved), 1,596 held-out conflicts rejected; both independent solvers verify predecessor/reference equivalence and reject complement controls. All 189 groups hit bounded plateau. 34 scoped tests passed and one optional PySAT test skipped. Static count, not runtime or global shortestness.
- **LOOP**: candidate policy selected on development and validation and frozen before the two independent holdout panels. 180,886 → 83,084 validation candidate executions (−54.07%), 370,924 → 196,942 heldout (−46.91%). Same 6,088/6,144 independently judged correct answers, zero policy/result mismatches, unchanged observations. Actual checkpoint resume. 15 focused tests. This is exact symbolic search efficiency, not a neural/quantum advantage or improved answer accuracy.
- **APEDP**: 73 accepted rewrites, up to 4 sequential passes, all 247 expression groups plateau and independently verify exact mathematical equivalence; 494 rejected coefficient/domain-hole controls, 6,669 fresh numerical probes, zero domain disagreement. Structural sharing alone reduces source-tree 2,364 operations to a 1,947-node DAG; incremental recursive compression to 1,874 is 3.75%, cumulative versus source-tree 20.73%. Existing mathematical meaning, including an inaccurate source expression's meaning, is preserved; not a new scientific discovery or measured runtime gain. 32 focused tests and pinned Ruff pass; wider dynamic regression interrupted at slow legacy native-GA test.
- **MAG-GRAV**: generic synthetic affine-ledger verification only. 264/264 truth/reference decisions and independent replays, 264/264 forgery controls rejected; 105 strict accepts, 146/146 inconsistent models reach finite neighbourhood plateau. Ordinary 2D products 516 → 499 (3.29%); deliberately directed dense stress 3,331 → 1,284 (61.45%); sparse-large 144 → 144. Aggregate 3,991 → 1,927 (51.72%, directed-heavy), certificate bytes 13,897 → 3,228. Added search work is paid upfront. 107 scoped tests pass. No physical actuator, levitation, gravity-control, uncertainty-tightening or universal performance claim.

The root independently replayed a focused subset of all five test suites **concurrently** via the shared runner: 39 tests passed (GTC 4, SCIENTIA-X 4, LOOP 5, APEDP 18, MAG-GRAV 8). This subset overlaps the repository-local suites; do not add the two totals as independent test counts. The five receipt-chain adapters also passed. All reported improvements are within their declared finite proposer families and concrete evidence scopes. Hosted CI is not green: at least AXIOM-LOOP's CPU regression jobs failed without recorded steps or retrievable logs; no broad hosted acceptance is claimed.

## Verified commits (before this shared audit integration)

| Repo | Existing review PR | Published commit | Exact tested tree |
|---|---|---|---|
| AXIOM-GTC | #7 | c56849ff77020a9350b5e6d956039279a6d35971 | 00a011126260b87d150b3883cce27223d5c0d2c2 |
| SCIENTIA-X | #55 | c8af776001c10beea1e19a7878fc9ab5018d83a0 | 69355ccec93de3a11020910c61485897811c8b29 |
| AXIOM-LOOP | #7 | cd6dcc87dee9a77f3e0e000e9fc2b5b0898c3808 | 557ace6edc40cb3fd19da95e26a17e3097e499d1 |
| APEDP | #104 | 8d9ee6eed00252a9cf9248a9c5f14b3cf2a46d97 | 64491cc7834fcb2eb86d1068c74de653075412bf |
| MAG-GRAV | #4 | c6f5cf7de60c6b61ec8bca7b4bc4b9e1abf016db | 85975dc6d90222e3d0318c309f8fe1fbfc2785b1 |

## Shared supervisor and reproduction

The five optimization loops have already run to their declared bounded
plateaux. To check the actual chain receipts again from the root of
AXIOM-LOOP:

```sh
E=docs/evidence/axiom-fleet-r7
unzip -q "$E/raw-receipts.zip" -d /tmp/fleet-evidence
(cd /tmp/fleet-evidence && sha256sum -c MANIFEST.sha256)
python scripts/research/fleet_receipt_adapters.py /tmp/fleet-evidence /tmp/fleet-evidence/adapter-audit.json
python scripts/research/fleet_manifest.py /tmp/fleet-evidence /tmp/fleet-evidence/heads.json
python scripts/research/axiom_fleet_audit.py audit /tmp/fleet-evidence /tmp/fleet-evidence/manifest.json /tmp/checked-fleet.json
python tests/test_axiom_fleet_audit.py
```

The runner accepts explicit local commands and pinned commits and does not
publish, execute shell strings, or schedule later work. The recorded
`run-plan.json` uses the actual tested local checkouts, whose Git trees equal
the published review commits above; change working directories/interpreters
and pin the corresponding exact published commits for another workspace.
Run from the common parent of the repo checkouts:

```sh
python /path/to/axiom-loop/scripts/research/axiom_fleet_audit.py run fleet-plan.json fleet-results --workers 5
```

For full independent benchmark replay use the reproduction commands in the
individual repository docs and their required external verifier dependencies.
The five native receipts, hashes, adapter audit, focused runner logs and
supplementary inverse-scaffold receipt are preserved here. A common receipt
protocol enables cross-project audit and future transfer; only the LOOP
benchmark additionally uses the independent SCIENTIA-X DSL evaluator today.
No automatic cross-domain mathematical transfer or homogeneous percentage
score is implied.
