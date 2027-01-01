# NEXUS-QOS bounded host optimizer/replay fleet

This is a running host-side research orchestrator for actual new Rust
components, separate from the OS kernel, and not a universal autonomous
research engine. It does not update production defaults, hosted services or
GitHub. Only four fixed trusted adapters execute; no caller-provided shell
commands. The filesystem and network tracks deliberately retain the incumbent
when a matched deterministic promotion metric is unavailable.

## Reproduce

From repository root, with the supplied V02 sources (including the independent
QEC reference), Python 3.12, Rust 1.85.1 with x86_64-unknown-none, C compiler,
GTC checkout:

```sh
python research/nexus-os/v02/tools/optimizer_fleet.py \
  --work /tmp/nexus-optimizer --v02 research/nexus-os/v02 \
  --loop . --gtc /path/to/axiom-gtc --rustc /path/to/rustc --max-jobs 2
# Use the exact reported checkpoint anchor for the next invocation.
python research/nexus-os/v02/tools/optimizer_fleet.py \
  --work /tmp/nexus-optimizer --v02 research/nexus-os/v02 \
  --loop . --gtc /path/to/axiom-gtc --rustc /path/to/rustc --anchor ANCHOR
# Repeat with the new anchor; completed jobs are reused, not re-executed.
python research/nexus-os/v02/tools/test_optimizer_fleet.py \
  --work /tmp/nexus-optimizer --v02 research/nexus-os/v02 \
  --loop . --gtc /path/to/axiom-gtc --rustc /path/to/rustc
```

The exact current campaign used the QEC adaptive source SHA256
`63d5b6b809d62e187cbb37180affd67e8d672bc97235c2d0e07c05262a2fe979`.
The manifest includes all fixed adapter sources, Python oracle source files,
engine, compiler executable hashes/version and fixed input recipe seeds. The
actual per-job panel and its canonical digest are stored separately from
semantic result, candidate/parent IDs, captured command arguments and stdout
hashes, and artifact-integrity hashes. Retained binaries are built anew for
each fresh job. Toolchain executable pins do not independently authenticate
an entire host OS or all transitive package binaries.

SQLite uses WAL and FULL synchronous transactions; one exclusive process lock
fences writers. Each job has a disjoint track/job/attempt directory. The receipt
is atomically renamed and fsynced before DB commit; interrupted jobs have no
complete row and may be retried in a fresh attempt. Completed receipts and
artifacts are validated by hashes and the exact deterministic cost predicate,
not rerun. A separately retained logical checkpoint anchor provides additional
tamper detection. Hashes are integrity identifiers, not signatures against
an attacker controlling all files and the saved anchor. Changed source or
manifest refuses and requires a distinct campaign. Fresh independent replay
can be requested by starting a new campaign directory.

## Actual current campaign

2 jobs executed in the first bounded invocation; explicit anchored continuation
executed 4 jobs and reused 2; anchored third invocation did zero completed
re-executions and reused all 6.

| Track/round | Matched comparison | Decision |
|---|---|---|
| Compiler 0 | 24 untuned random circuits, 2,976 exact matrix entries; Python adjacent gates 301 → Rust extended 286 | Local promote (all objective rows nonworse, 8 strict) |
| Compiler 1 | Feed accepted optimizer output back into the real compiler on 24 fresh circuits, 3,120 full signed entries; 283 → 283 gates | Plateau, retain accepted |
| QEC 0 | 32 fresh bounded categorical channels, 3,532 exact joint states; dense visits 41,480 → adaptive 27,498, transitions both 2,571 | Local promote |
| QEC 1 | Genuine candidate: reorder independent locations before adaptive evaluation, 32 fresh channels/6,996 states; visits 57,415 → 47,599, transitions 6,125 → 5,390 aggregated | Reject: componentwise strict Pareto fails despite aggregate gain |
| File service | Fresh native host-file oracle, 846 process calls; 64 matching no-op writes, zero sectors written; transactional cut/corruption controls | Retain (no matched prior source) |
| Distributed host | 250,141 GHZ40 preparations/10,005,640 logical slots; actual loopback network, local, and prior stream hash all equal; 4 fresh and 4 resumed shards | Retain local, no deterministic total-speed gate |

Compiler exact resource vector = total gate count, CCX/CCZ, H/T/TDG count.
QEC vector = state visits, transitions, scratch bytes, with exact integer mass,
MAP decision, denominator and failure independently checked against Fourier
reference. A winner must have no worse metric on **every** matched panel row
and a strict improvement in at least one; ties and even aggregate-only
improvements are retained as negative outcomes. File service is a validation
job, not a cheap comparison to a fabricated unconditional-write baseline.
Network correctness remains bounded host loopback, not native guest TCP
or physical distributed QPU; elapsed wall time alone cannot promote.

Seven hostile checks passed (mis-matched anchor, concurrent writer,
three non-Pareto/tie cases, forged promoted decision with rehashed receipt,
and modified source identity). The run preserves actual rejected candidates
and full replayable source/panel artifacts. Compiler and decoder decisions
are only the finite campaign's local incumbent choices; no claim of general
recursive self-improvement or lower physical circuit error. Growth beyond this
bounded two-round search requires a new reviewed proposal policy and fresh
validation; a stale campaign cannot silently change its source or policy.
