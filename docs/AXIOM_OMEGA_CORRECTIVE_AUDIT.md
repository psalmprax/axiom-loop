# AXIOM-OMEGA cross-repository corrective audit — 2026-12-26

This is a corrective implementation, not a decoder competition run, scientific
breakthrough or production promotion. The existing stage-targeted draft PRs
are the integration boundary. No frozen receipts, thresholds in APEDP's
preregistration, or competition submission were modified.

## Evidence contract v1

- `axiom.dqi.receipt/v1`: validate identity (SHA-256 circuit, verifier and
  simulator digests; salt/seed; shot/batch budgets), status, positive finite
  score, width, error counts and finite confidence bound. Legacy nested
  score-component and flat R9 simulator-core receipts remain readable.
  Explicit unknown schema or inconsistent declared scope is rejected.
- Simulator-core-only evidence is diagnostic, not equivalent to a full
  score-component receipt. Local promotion requires two distinct candidate
  seeds, a uniquely matched passing baseline per candidate, full 102,400-shot
  budgets, strict score improvement in every pair, verified source/interface
  and at most 889 physical qubits. The historical R4 unit test explicitly
  retains its historical 899-width criterion. Even a passing local gate never
  asserts a leaderboard record or an unmodified official CLI completion.
  Schema and digest validation are not independent authentication of a
  producer; receipt provenance still requires trusted execution and replay.
- `axiom.interval-allocation/v1`: exact integer half-open lifetimes, release
  kinds HMR/ZERO/END, nonnegative wire/slot IDs, per-wire and per-slot
  disjointness and a witnessed optimum. GTC produces; APEDP verifies without
  importing the allocator. Historical unversioned receipts remain readable.
- Fixed review holdout history is immutable to callbacks, empty panels are
  refused, and the caller's development input is not modified.

## Coordinated corrections

| Finding | Implementation |
|---|---|
| A01, A05, A13 | Admission validates both receipt formats and baseline status; default width target 889 |
| A02 | Immutable seen-history snapshot, copied panels, no empty panels |
| A03, A04, A07 | Independent allocation certificate and compiler input validation |
| A06 | Single-degree and malformed tensor handling |
| A08 | Nonfinite MSE/overflow rejection in both proposer scoring paths |
| A09, A10 | Finite identifiable calibration, QR covariance, constrained nonrobust fits |
| A11, A15 | Separate frozen-historical and current-research CI processes and pin sets |
| A12 | Native CSS helper no longer collected as a test |
| A14 | All six OMEGA Lean targets and explicit kernel checker |
| A16 | Legacy report unresolved names, imports, and unreachable code |
| A17 | Fresh process per fork-sensitive module; all other tests remain one process |

Current-research companion revisions are in
`scripts/research-project-pins.txt`. The current suite expects siblings in the
workspace and rejects wrong tracked revisions unless a maintainer explicitly
requests a local worktree run. Frozen historical pins and independent
cross-verified evidence manifests are not rewritten. Hosted checks and full
official/Lean/Rust/hardware validation remain separate acceptance conditions.

## Local verification scope

The current companion suite passed 166 tests after the final schema and
actual historical-receipt regressions; focused admission,
interval, scoring, calibration, report and native fixture regressions passed.
The native GTC subset passed 43 with 23 skips; MAG-GRAV calibration/dynamics
subset passed 14. The complete prescribed APEDP run exceeded the time budget
at the legacy native GA test; the bounded remaining dynamic suite passed
278 tests with two skips (the native GA and quantum compilation modules were
excluded from that bounded run). Lean is unavailable here; the new checker
explicitly fails in that situation. The SCIENTIA-X broad test runner preserves
the worker's fail-closed native-thread guard and emits separate JUnit reports.
The managed Python runtime also refuses `posix_spawn(setsid=True)`; an
unsupported spawn is not treated as successful discovery.
Full hosted CI, complete official DQI, Rust and accelerator tests are
outstanding. Do not merge solely on the basis of these bounded tests.
