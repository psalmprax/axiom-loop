# A second pass for unsolved tasks

Run the [research controller](research.md) first. If it finds a verified answer,
keep it. Otherwise try a more expensive solver on the same visible examples.
This preserves prior successes and also preserves mistakes that passed the visible
judge. A retry earns no promotion rights and receives its own work counters.

## Original 10,000-task replay

| Hidden evaluation | Generation 16 | Controller | With second pass |
|---|---:|---:|---:|
| List programs | 3,966 | 4,585 | 4,906 |
| Rational equations | 4,590 | 4,993 | 4,993 |
| Total | 8,556 | 9,578 | 9,899 |
| Accuracy | 85.56% | 95.78% | 98.99% |

This is a development-set replay of previously reported results. The solver retried
328 programs and made 14,490,185 additional native transitions. Of these tasks,
321 passed hidden checks, six passed only the visible judge and one remained
unsolved. Every MAG task had a visible fit before retries. Replaying the saved model
and giving it more search compute explains this gain. Training was unchanged.
[Per-seed counters](../runs/deep-search/retries-10k.json)

## Fresh stress and transfer probes

Earlier development on draw 71931 produced 116/200 hidden passes versus 40/200
with the controller alone. After adding a second beam ranking and a wider search
over equation operands, the final implementation ran against a separate draw
815027 with seed-0 weights from the original 10-seed campaign.

| Planted size | Controller hidden | With second pass, visible | With second pass, hidden |
|---|---:|---:|---:|
| 10 list operations | 2/50 | 45/50 | 24/50 |
| 25 list operations | 0/50 | 25/50 | 4/50 |
| 15 equation nodes | 27/50 | 50/50 | 50/50 |
| 31 equation nodes | 3/50 | 40/50 | 40/50 |
| Total | 32/200 | 160/200 | 118/200 |

The two draws differ. Estimate the benefit within a row, never by subtracting
one draw's total from the other. The 25-operation results show substantial
ambiguity with only five observations. This probe uses a single controller
and a small sample per size. [Stress answers and counters](../runs/deep-search/stress.json)

On a separate 24-task noisy APEDP sample, the expanded method passed 14 hidden
checks against 6 for the prior proposal method, with the same number of proposals
per task. The upstream governance manifest covers a different specification hash.
These results are exploratory and cannot authorize a promotion.
[APEDP verdicts and governance status](../runs/deep-search/transfer.json)

## Use an existing controller

Use a Linux checkout with Python 3.12, NumPy, SciPy, SymPy and a C++17 compiler
named `c++`. Use the project revisions installed by the [memory quick start](../README.md#try-the-memory-model).
The new code compiles in a temporary directory. The caller does not supply source code.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export AXIOM_LOOP_NNPS="$PWD/.test-projects/non-neural-program-search"
export AXIOM_LOOP_MAGGRAV="$PWD/.test-projects/mag-grav"

# After extracting the 50-seed checkpoint at the repository root
paths=(scale50/parent scale50/data scale50/refs scale50/out)
python -m axiom_loop.deep_audit "${paths[@]}" scale50/retries --workers 4
echo '{"ins":[[3,1,3],[2,5,-1,0],[4,4,0,1],[9,4,2],[4,1,-1]],"outs":[[3,1,3],[0,-1,5,2],[1,0,4,4],[2,4,9],[-1,1,4]]}' |
  python -m axiom_loop.deep.study solve "${paths[@]}" --seed 0 --domain nnps
```

The example returns `rev`. Use `--extended` for larger grammar limits.
The native list fallback accepts five paired examples with at most twelve integers
per list. For other input shapes use the original controller. The equation solver
takes the original MAG training and holdout grids with positive rational intervals.

For the earlier archive use `paths=(g16/parent g16/data g16/refs g16/out)` instead.
The following commands replay historical tasks. Keep the output directories separate.

```bash
paths=(g16/parent g16/data g16/refs g16/out)
mkdir -p local-study
python -m axiom_loop.deep.study compare "${paths[@]}" --output local-study/retries
python -m axiom_loop.deep_audit "${paths[@]}" local-study/retries
python -m axiom_loop.deep.study stress "${paths[@]}" --draw 815027 --count 50 --output local-study/stress.json
```

For the optional transfer experiment, install the full test dependencies and set
`AXIOM_LOOP_APEDP` to the pinned science checkout. Run
`python -m axiom_loop.transfer_study "${paths[@]}" local-study/transfer.json`.
Both arms receive the same number of proposals. The expanded search tries signed
offsets and nonlinear compositions with constant fitting on a grid, then ranks on
separate visible rows. APEDP retains the final decision and replication checks.
The probe records upstream specification drift and never promotes a model.

## How to interpret the work counters

- List synthesis applies each instruction to all five examples, rejects unrecoverable
  length changes, deduplicates states and joins compatible forward and inverse paths.
  Fingerprint collisions can discard a branch. A match always needs full equality,
  the upstream DSL and independent replay. The standard fallback allows 500,000
  transitions. Extended mode allows 2 million and an alternate search with 2.5 million
  more if the first fails. Empty outputs, bounded arithmetic and floor division follow
  the upstream language. The beam is heuristic and can miss valid programs.
- Equation synthesis indexes 88,373 training vectors for subtrees up to 13 nodes.
  It solves for missing summands, factors, numerators and denominators. For a scaled
  sum, removing the target direction makes the two remaining vectors opposites.
  Floating-point searches propose candidates. Exact rational arithmetic checks the
  first feasible training fit against held-out intervals. There is no retry after
  that held-out verdict in the equation fallback. A two-subtree join can reach 27
  nodes. Success on a planted 31-node law can reflect a shorter equivalent formula.
- Search transitions, index queries and training checks are separate counts. Adding
  them to the older controller's normalized charges would require calibration. The
  solver reports the base cost and extra work separately. Rebuilding the compiler
  output and index also takes time.
- The audit checks the protocol, ledger decisions, artifact digests, task separation,
  recorded answers and hidden outcomes. It requires exactly one retry entry per
  previously unsolved case. It does not certify training, reproduce elapsed time
  or independently count internal native instructions.

## Scaling protocol

The 50-seed study starts with the same promoted generation-16 memory snapshot.
Each continuation makes 100 small updates and gets 240 cost-gate tasks and 1,000
final tests per domain. The 100,000 final tasks exclude the earlier campaign's
reserved and practice keys. The coordinator assigns keys in deterministic order.
MAG uses the same weighted grammar and exact project measurements. It rejects
constant measurement vectors and deduplicates on exact grid values within each
64 accepted draws. This changes sampling relative to the original symbolic
string deduplication. Repeated laws at different scales and familiar prompts
are still possible. Compare methods within the same cohort.

The following reproduces the experiment from the 10-seed archive. The parent
ledger and earlier research attempts already account for indices 1 through 31.
Indices 32 through 81 are reserved for this exact reproduction. Replaying them
does not supply new evidence. For an independent continuation pass the latest
completed archive as the previous campaign and use a new directory. No global
registry coordinates separate copies of the same parent.

```bash
paths=(g16/parent new-study/data new-study/refs new-study/out)
python -m axiom_loop.deep.cohorts "${paths[@]:0:2}" g16 --workers 7
python -m axiom_loop.research.reference "${paths[@]:0:3}" --workers 8
python -m axiom_loop.research.run init "${paths[@]}" --ablate 0
python -m axiom_loop.research.run work "${paths[@]}" --workers 8
python -m axiom_loop.research.run report "${paths[@]}"
python -m axiom_loop.deep.study compare "${paths[@]}" --output new-study/retries --workers 6
python -m axiom_loop.deep_audit "${paths[@]}" new-study/retries --workers 8
```

The retry comparison requires every included model to have passed its cost gate.
It stops on a rejected model. The ordinary research report always includes the
fallback to the parent for rejected seeds.
