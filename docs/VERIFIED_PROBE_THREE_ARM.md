# Independent three-arm probe planner follow-up

This is a fresh, post-freeze comparison of the existing planners, not another
training result or a comparison against archived candidate counts alone.
The tested AXIOM-LOOP commit is `cd04a1eeda2d987954420e158f7f89d9e3728304`;
the independent SCIENTIA-X interpreter is at
`c8af776001c10beea1e19a7878fc9ab5018d83a0`.

The plan fixes two new seeds, 96 length-five tasks per seed, all eight targets,
two policies, three repeated trials, and random arm order within each case and
trial. Both interpreters check each observer call. A separate set of 32 queries
per task determines answer correctness outside timed execution. All three arms
have exactly identical actions, answers, status, survivors, observer inputs,
and judge outcome over all 3,072 target-policy cases and every repeat.
There are 3,050 correct cases per arm, not a model accuracy improvement.

| Metric | Legacy | Lazy | Incremental |
| --- | ---: | ---: | ---: |
| Candidate executions / single pass | 184,648 | 97,342 | 94,065 |
| Observer calls / single pass | 6,144 | 6,144 | 6,144 |
| First pass sum of timed deploy calls (ms) | 3,237.62 | 1,026.58 | 987.82 |
| Subsequent two passes combined (ms) | 6,193.31 | 2,002.54 | 1,903.45 |
| Median first call per case (µs) | 1,010.65 | 118.31 | 119.67 |
| Median repeat call (µs) | 994.25 | 111.83 | 111.17 |

Lazy cuts candidate evaluations by 47.28% versus legacy. Incremental cuts
49.06%, or another 3.37% versus lazy. Aggregate timed deploy calls including
the observer are 3.28x faster than legacy on first trials and 3.25x on repeats.
Incremental is 3.78% / 4.95% faster than lazy on aggregate, and both seeds
show the same direction. On exact policy the incremental first/repeat sums
improve 6.14%/5.88% over lazy; on longest policy the first sum is 3.99% slower
and repeat sum 1.85% faster. Thus the small extra refinement is not a universal
latency win. The default remains legacy and both alternatives remain opt-in.
The measurements are in-process, first versus repeated case calls, not
cold-process/system startup. They measure a local simulated observer,
not remote observation latency, a neural training gain, or quantum advantage.

## Reproduction

The directory `docs/evidence/verified-probe-three-arm/` contains the exact
executed harness, its pre-run fixed plan, and a gzip receipt with all 3,072
paired per-case rows, timings, counts, and summaries. Copy the harness and plan
to a clean work directory, clone the pinned LOOP and SCIENTIA-X commits into
`repo` and `scientia` there (respectively), install the pinned project
dependencies, and run from that directory:

```sh
PYTHONPATH="$PWD/repo:$PWD/repo/scripts:$PWD/scientia/src" OPENBLAS_NUM_THREADS=1 python compare.py
```

The harness refuses to overwrite an existing receipt. Timing is descriptive
and expected to vary across machines. The prior fleet runner remains a
focused test replay plus archived-receipt hash audit, not an attestation of
fresh receipt generation. This follow-up explicitly generated new evidence.
