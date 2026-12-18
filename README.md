# axiom-loop

One self-improving loop around three projects, with one shared model built and
run by [axiom-gtc](https://github.com/psalmprax/axiom-gtc):

| Project | Task the model gets | Judge (imported from the pinned checkout) |
|---|---|---|
| non-neural-program-search | 15 discrete I/O features of a list-processing task | the project's DSL executor, inside the project's own best-first `search` |
| mag-grav (OMEGA) | scale-free fingerprint of exact rational observations | the project's `propose` interval rule and `replay` held-out rule, in exact `Fraction` arithmetic |
| APEDP-X | statistical fingerprint of noisy rows y = f(a, b) | `main_search.discover`: constant refit, contest against rivals on fresh measurements, adequacy check |

## The loop

```
incumbent = the projects' own non-neural search (uniform proposals)
repeat:
    check pins (commit + file hashes), holdout seals, ledger chain
    fresh training tasks per project (any that equal a holdout task are dropped)
    incumbent searches them; only judge-accepted solutions become training data
    candidate = incumbent trained on all verified data (torch, CPU)
    candidate and incumbent run on the frozen holdouts (axiom-gtc NativeNeoX)
    promote iff pooled one-sided sign test p <= 0.05 and no project is
        significantly worse (same test, other direction)
    every step is appended to a hash-chained ledger
```

What the loop can change: model weights and its own training set. What it
cannot: the judges (pinned, re-hashed before every collection and evaluation),
the holdouts (sealed), the gate and the ledger (code outside the loop).

## Self-improvement options

**Archive (`--archive`, Darwin Gödel Machine style).** Every child model stays
in an archive as a possible parent. Each iteration draws a parent with weight
`sigmoid(10 * (score - median score)) / (1 + children)`, score being the mean
solved fraction on the holdouts, so strong models are favoured, much-used
parents are discounted and no model is ever ruled out (a weaker one that opened
a new direction can still be built on). The uniform baseline stays in the
archive as a restart point. Without `--archive` the parent is always the
incumbent. Either way the incumbent changes only through the gate.

**Human sign-off (`--approval human`).** A child that passes the gate is
written to the ledger as `pending`, with a review packet in
`runs/<run>/review/<tag>.md`: per-project wins, losses and p-values, and the
holdout tasks it won and lost with its answers and whether each answer is
wrong per the hidden truth. Nothing is promoted until a person runs

```
python -m axiom_loop.approve runs/<run> --list
python -m axiom_loop.approve runs/<run> cand-3 --by NAME [--reject] [--note TEXT]
```

An approval is refused if the weights on disk differ from the gated model, or
if another model was promoted after the candidate was gated (re-gate first).
The incumbent is read from the ledger, so a running loop picks up an approval
at its next iteration; ledger appends are file-locked for this.

**Operator card and harness pin.** The first ledger records state what the
run may change (weights, its verified training set) and what it may not
(project verifiers, holdouts, gate, ledger, adapters). The loop's own judging
code is hash-pinned at start and re-checked every iteration, alongside the
project verifiers.

## The model

A GPT-NeoX built from scratch (128 wide, 4 layers, 160-token vocabulary shared
by all three projects: ASCII prompt characters plus each project's answer
tokens). Training is torch autograd on CPU. Every proposal during search and
every served reply is computed by axiom-gtc's native NeoX engine
(`NativeNeoX`), at FP32 by default; `tests/test_model_serve.py` checks it
against torch.

Search is grammar-masked best-first: the model orders the candidates, the
grammar keeps every candidate legal, and 2% uniform smoothing keeps every
legal candidate reachable, so a bad model makes search slower, never
incomplete.

## Served arm

`python -m axiom_loop.serve runs/<run>/models/<tag>` serves the model on
127.0.0.1 as an OpenAI-compatible `/v1/chat/completions` endpoint. The user
message is `<domain>: <prompt>`; the reply is a JSON list of grammar-valid
answers, most likely first. `serve.Client` gives identical answers in-process
or over HTTP, so an agent can switch to a real instruct model behind the same
API without code changes. Plain http is refused for anything but this machine.
APEDP-X's own LLM client (https-only for API keys) is not touched.

## Running

```
export AXIOM_GTC_SRC=/path/to/axiom-gtc/src AXIOM_GTC_LIB=/path/to/libaxiom_gtc_native.so
export AXIOM_LOOP_NNPS=... AXIOM_LOOP_MAGGRAV=... AXIOM_LOOP_APEDP=...
python -m pytest                       # ~2 min
python -m axiom_loop.loop --workdir runs/r1 --iterations 4 [--archive] [--approval human]
```

APEDP-X needs `pint`, `sympy`, `scipy`, `pandas`. Each checkout must be clean
in the pinned files (the pin refuses uncommitted changes).

## Known limits

- The served model is the same small model; it answers in each project's task
  format, not free text. A real instruct model needs its weights and more RAM.
- APEDP-X counts a solution only when its contest confirms the model's
  formula. A law the project's first pass settles on its own gives the model
  no credit and no training data.
- The search code is fixed; the loop improves weights, not its own harness.
  Letting it edit its own search or adapters needs a model that can write
  code; the harness pin would then have to become a per-candidate review.
- Prefix reuse: `NativeNeoX` has no public rewind, so each expansion re-runs
  its prompt (cached per prefix). A rewind call in axiom-gtc would cut that cost.

## First run (runs/r2, 3 iterations, ~18 min on 2 CPU cores)

Gate decisions (frozen holdouts: 60 NNPS, 50 mag-grav, 30 APEDP-X tasks;
solved = accepted by the project's judge):

| | NNPS solved | mag solved (mean candidates) | APEDP verified / correct |
|---|---|---|---|
| uniform search (start) | 25 | 32 (431) | 1 / 1 |
| iter 1 candidate, promoted (p < 1e-9) | 34 | 41 (181) | 3 / 1 |
| iter 2 candidate, promoted (p = 0.016) | 37 | 41 (162) | 2 / 1 |
| iter 3 candidate, rejected (p = 0.10) | 41 | 40 (174) | 2 / 1 |

Final model vs uniform on fresh tasks no gate saw (`scripts/final_test.py`):
NNPS 54 vs 32 of 60 (53 paired wins, 0 losses), mag 41 vs 34 of 50 with mean
candidates 162 vs 406 (41 wins, 0 losses), APEDP 0 vs 0 of 30. NNPS varies a
lot between 60-task samples: on three more sets the model solved 37, 43, 45
against uniform's 25, 26, 33.

APEDP-X: no real gain. All 6 APEDP training examples were laws APEDP-X
confirmed that do not match the hidden law, so the judge's own wrong-law rate
leaks into the training data there. One `discover()` call raised
`LinAlgError` inside `contrast_confirmation.fit_candidate` on a model proposal;
the adapter records that as a judge error with no credit.

The same frozen holdout decides every gate, so repeated gates carry some
selection effect; the fresh-task check above is the unbiased number.

## Archive run (runs/r3-archive, 3 iterations, ~18 min)

Same seeds as runs/r2. Iterations 1 and 2 drew the incumbent as parent
(weights 1.0, then 0.79), so they match r2 exactly: cand-1 and cand-2 promoted.
Iteration 3 drew cand-1 (weight 0.29) rather than the incumbent cand-2 (0.59);
its child solved 41 of 60 NNPS holdout tasks (incumbent 37) but was not
significantly better pooled (p = 0.13) and was rejected. It stays in the
archive as a possible parent. Three iterations are too few to show whether the
archive helps; that needs longer runs.
