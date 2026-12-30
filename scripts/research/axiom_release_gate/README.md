# AXIOM per-release evidence gate (v1)

Run this gate for **every proposed research release** R(n+1), before any
claim that it replaces the previous benchmark. It is not a scheduler.
It makes reporting negative results easy while preventing a kernel,
synthetic panel or absent transfer from being presented as an evaluated
complete quantum decoder or hybrid quantum LLM.

## Procedure

1. **Freeze the incumbent and test plan before generating the candidate.**
   Save the exact baseline executable/decoder artifact or model checkpoint,
   the held-out input dataset, the conditions (simulator build, noise profile,
   seed/shot or sample budget, hardware, precision, model hyperparameters,
   decoding/tokenizer configuration as applicable), and the panel JSON.
   Seal SHA-256 digests in `benchmark-lock.json`. Store the digest in a
   previously published benchmark record or signed release metadata. Do not
   silently reset the baseline or panel when the challenger fails.
2. **Apply the candidate at the actual requested scope.** Track
   `complete_decoder` and `hybrid_quantum_llm` separately. For each
   matched panel run both immutable artifacts with the same held-out inputs
   and conditions. Retain the actual benchmark/test logs or verification
   receipts and exact counts. A scope-specific standalone kernel experiment
   is `kernel`; end-to-end effects outside the two mandatory targets are
   `system`. Either can supply useful evidence, but neither substitutes for
   testing the complete decoder and hybrid LLM.
3. **Record negative cases explicitly.** If the new mathematics does not
   change a target, use `nontransfer` with explanation. If no runnable
   candidate materialized, use `no_candidate`. If a genuine external
   obstacle prevents testing, use `blocked` with the precise reason.
   Add evidence file references when available. A failed executed candidate
   is still `tested` (with its measured error counts and rejected status).
   Synthetic/proxy results may be recorded as such, never promoted.
4. **Validate and report.** Run:
   
   ```sh
   python3 release_gate.py release.json --expect-lock-sha256 <previously-frozen-digest>
   ```
   
   The gate returns exact fractions for objective metrics (no floating
   round-off), candidate acceptance and correctness regression flags,
   per-scope status, and whether each proposed promotion is supported.
   Preserve the manifest, all evidence bytes, and the gate output alongside
   the release. Optionally independently record the final manifest's
   SHA-256 and recheck with `--expect-manifest-sha256`.
5. **Promote only approved claims.** Never use a failed/no-candidate/
   nontransfer/blocked/proxy/synthetic/mismatched-panel result as a benchmark
   improvement. A scoped promotion refers only to the predeclared objective
   across the included held-out panels. It is not universal superiority.
   Global promotion requires both actual mandatory tracks to pass and not
   regress on their locked panels, plus a strict admitted improvement of at
   least one changed artifact. An unchanged artifact may be retested as a
   descriptive tie, but cannot provide a strict scoped promotion.

## File conventions

All references are objects of the form
`{"path":"relative/file.ext","sha256":"64-lowercase-hex-digits"}`.
Paths must resolve inside the directory containing the release manifest;
hashes are checked against the actual bytes. For a multifile executable,
checkpoint or evidence package, use a real reproducible archive and hash
that exact file, not just a filename or git commit mention. JSON is parsed
strictly (duplicate keys and nonstandard constants are rejected).

### Minimal descriptive manifest

This is illustrative only; it is **not** R6 transfer evidence.

```json
{
  "schema": "axiom-release-gate/v1",
  "release": "Rn+1",
  "tracks": [
    {
      "scope": "complete_decoder",
      "status": "no_candidate",
      "reason": "No new complete runnable decoder yet."
    },
    {
      "scope": "hybrid_quantum_llm",
      "status": "nontransfer",
      "reason": "A decoder arithmetic change has not reached the model."
    }
  ],
  "claims": {"promote_scopes": [], "promote_release": false}
}
```

This manifest is valid descriptive reporting, but has no performance or
promotion eligibility. The negative statuses may also include an optional
array of hashed `evidence` files.

### Tested track

A `tested` track requires these fields:
- `scope`: `complete_decoder`, `hybrid_quantum_llm`, `kernel` or `system`.
  Each may appear once; both mandatory scopes must be recorded.
- `status`: `tested`.
- `evidence_kind`: `actual`, `synthetic` or `proxy`.
- `baseline_artifact`, `candidate_artifact`: the exact file references.
- `panels`: nonempty list of objects with three file references:
  `panel`, `baseline_run`, `candidate_run`. Distinct panel IDs/digests
  are required. The panel and run files must match exactly.
- Optional `notes`.

A panel JSON file:

```json
{
 "schema": "axiom-release-gate/v1",
 "scope": "complete_decoder",
 "panel_id": "official-locked-seed-v1",
 "heldout": true,
 "dataset": {"path":"heldout.bin","sha256":"<digest>"},
 "conditions": {"path":"conditions.json","sha256":"<digest>"},
 "samples": 4096,
 "objective": "q2_mean_tlike",
 "limits": {
   "failed": 0, "value_errors": 0, "restoration_errors": 0,
   "phase_errors": 0, "other_errors": 0
 }
}
```

A `complete_decoder` run receipt JSON file, separately for both artifacts
(values illustrative only):

```json
{
 "schema": "axiom-release-gate/v1",
 "scope": "complete_decoder",
 "artifact_sha256": "<this artifact digest>",
 "panel_sha256": "<frozen panel digest>",
 "dataset_sha256": "<dataset digest>",
 "conditions_sha256": "<conditions digest>",
 "samples": 4096,
 "correct": 4096,
 "failed": 0,
 "errors": {
   "value_errors": 0, "restoration_errors": 0,
   "phase_errors": 0, "other_errors": 0
 },
 "raw": {
    "qubits": 900, "static_tlike": 317207,
    "sampled_tlike_total": 1291856640, "instructions": 163901981
 },
 "execution_evidence": [
   {"path":"raw-verifier-receipt.json","sha256":"<digest>"}
 ]
}
```

`failed` is the count of distinct failed samples, while error categories
may overlap. The gate checks correct+failed=samples and the arithmetic
bounds on the category union; it does not fabricate a union by summing
overlapping counts. Required decoder raw fields are qubits, static T-like
count, sum of sampled T-like counts, and instruction count.

For the hybrid model, the panel has limits `{"failed": <locked cap>}`.
The run receipt has the same common fields, no `errors` object, and the
additional top-level `model_kind` of `hybrid_quantum` or `classical`.
Its raw counts include `quantum_qubits` and `quantum_calls`. To establish
actual hybrid-to-hybrid validation, both artifacts must explicitly be
hybrid and execute at least one quantum call on positive qubit count.
The sample unit (e.g. held-out next-token targets, equation discoveries,
logical-QEC reasoning items) is declared in the hashed conditions and must
be matched. Report separate panels for distinct objectives or sample units.
A classical-control or zero-quantum ablation is useful descriptive evidence,
not a new hybrid-to-hybrid benchmark.

For kernel/system use common count fields and limits `{"failed":...}`.
Provide the exact raw count needed for the predeclared objective; no
irrelevant decoder/model data is required.

### Supported objective definitions

The gate has predefined directions and exact arithmetic:
- `error_rate` = failed/samples (lower); `accuracy` = correct/samples (higher).
- `q2_mean_tlike` = qubits² × sampled_tlike_total/samples (lower).
  This is a declared **cost proxy**, not automatically the official
  competition score. Use `official_score` if an authoritative exact
  integer numerator and positive denominator are present in raw data,
  with the score formula/version in frozen conditions.
- `mean_tlike` = sampled_tlike_total/samples; `static_tlike`, `qubits`,
  `instructions` are integer counts (lower).
- `mean_nll_nano` = nll_nano_sum/samples; the sum is in fixed-point
  nanounits and must use the same rounding convention in conditions.
  This is exact for recorded quantized measurements, not real-valued exact NLL.
- `elapsed_ns`, `peak_bytes`, `parameters` (lower), where appropriate.

Select the relevant complete-decoder score and model quality objective before
running candidates. If multiple quality/performance dimensions matter, create
separate locked panels, or report supporting raw counts without presenting
a narrow objective as overall superiority. Acceptance limits are supplied by
the actual benchmark protocol, not arbitrarily changed to turn a loss into
a win. The gate additionally disallows any candidate failure-count regression
against baseline for promotion, even within an accepted cap.

### Benchmark lock

```json
{
  "schema": "axiom-release-gate/v1",
  "tracks": {
    "complete_decoder": {
      "baseline_artifact_sha256": "<frozen baseline digest>",
      "panel_sha256s": ["<frozen panel digest>"]
    },
    "hybrid_quantum_llm": {
      "baseline_artifact_sha256": "<frozen checkpoint digest>",
      "panel_sha256s": ["<frozen panel digest>"]
    }
  }
}
```

Include the lock file reference as top-level `benchmark_lock` in the
release manifest. Without a lock, or with an unmatched locked baseline or
panel set, an otherwise valid measurement can still be described, but
cannot be promoted. Lock entries are also allowed for the kernel/system
tracks. The checker cannot prove when a lock was created; an externally
recorded digest is the operational evidence of precommitment.

### Claims and exits

`claims.promote_scopes` is a list of explicitly requested scope benchmark
promotions; `claims.promote_release` requests overall promotion. Unsupported
claims result in exit 3, not silent approval.

- **0:** structurally valid evidence, no unsupported promotion request.
  This includes blocked, nontransfer, no candidate, and unsuccessful tested
  releases when correctly reported as descriptive.
- **2:** structural, file/hash, panel identity, count consistency or input
  error. Fix evidence collection before reporting as a matched benchmark.
- **3:** evidence is structurally valid but one or more requested promotion
  claims are unsupported.

Inspect `release_eligible`, `tracks.<scope>.eligible` and
`actual_validated`, not exit 0 alone. An improvement can be scoped to an
individual target even if the other target is blocked, but this never
qualifies as overall promotion.

## Boundaries

This is a deterministic evidence-integrity and claim-policy checker, not a
trusted hardware attestation, a physical quantum advantage evaluator, or a
proof the benchmark producer was honest. It binds the actual binary,
checkpoint, held-out data, conditions and retained execution evidence to
the recorded run data, checks arithmetic and scope, and refuses false
promotion claims evident from those records. A party who fabricates all
artifacts and hashes can still lie: independent reproduction, authentic
verifier receipts, exact environment records and external frozen-lock
publication remain necessary. The unit test fixtures are synthetic and
exist solely to validate the gate branches, including synthetic fixtures
that exercise the `actual` branch label for testing; they are not research
performance results.

Run the unit/adversarial tests:
```sh
python3 -B test_release_gate.py
```

