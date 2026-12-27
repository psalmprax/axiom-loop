# Pinned local dependencies

This standalone study deliberately reuses the actual project compiler and independent verifier rather than copying and potentially diverging from their source. It needs Python 3 (standard library only for this study; the pinned repository packages may import their ordinary dependencies) and two **local reconstructed checkouts** from the earlier verified packages:

| Repository | Exact local checkpoint | Exact Git tree |
|---|---|---|
| AXIOM-LOOP R9.1 | `70d30561981937d3b3c2445dc9acf39b950564c0` | `e78ed19597dee90ecda3a5bff13094729d2fa0ea` |
| APEDP R7 | `7450b271e0f2dd7bf26e3aaa199af4e6f05b26b8` | `5a09fe8e095a6414b29ec12975335467367ba482` |

Reconstruct LOOP from exact R5 stage base `16427604105e9914e4ddf184c9ebcbb34368efd0`, apply `AXIOM-QEC-R7/patches/axiom-loop-observed-r71-complete.patch` from **AXIOM-QEC-R7-verified-checkpoint.zip**, then `AXIOM-QEC-ARITHMETIC-R9/patches/axiom-loop-adaptive-r91-incremental.patch` from **AXIOM-QEC-ARITHMETIC-R9-verified-checkpoint.zip** using `git am`. The earlier R6 compiler code and exact source evidence are included in those patches. Reconstruct APEDP from R5 stage base `834056b8731e32e2a126e23302bad60fbefcc397`, apply the prerequisite APEDP R6 incremental patch from **AXIOM-FIRST-PRINCIPLES-R6-verified-checkpoint.zip**, then `AXIOM-QEC-R7/patches/apedp-vqc-r7.patch`. See the exact-package replay readmes for patch names/base checks. Commit timestamp may differ on replay; Git **tree** hashes and source-file hashes must match. Do not apply cumulative patches twice or assume live stage contains later local work.

From the standalone R10 directory, point `LOOP` and `APEDP` to those reconstructed repository directories (any local names are fine):

```sh
export LOOP=/path/to/reconstructed-loop
export APEDP=/path/to/reconstructed-apedp
export PYTHONPATH="$LOOP:$APEDP"
python check_dependencies.py
python -m unittest -v
# Already frozen fixtures can be evaluated directly without re-reading source records:
python position_experiment.py evaluate frozen-position-fixture.json /tmp/position-evaluation.json
python position_experiment.py analyze frozen-position-fixture.json /tmp/position-evaluation.json /tmp/position-analysis.json
python arithmetic_charts.py run frozen-position-fixture.json frozen-direct-fixture.json /tmp/direct-results.json
# To regenerate the original source fixture (requires exact LOOP receipts):
python position_experiment.py freeze "$LOOP" /tmp/frozen-position.json
```

`check_dependencies.py` verifies the exact module source content before test replay. Candidate/formula proofs depend on the pinned independent verifier, not a local replacement. No credentials or internal directory prefixes are stored in the frozen numerical receipts. The placeholder paths above are user-supplied local paths, not a disclosure of environment internals.

## GTC coherent readout dependency

Use sibling `axiom-ir-gtc` local R10.1 checkout head
`13d79e5ddc38a3c1eb9e1ece59b0e82381a8379e`. The tested source files
`exact_frame_simulator.py` and `exact_batch_readout.py` are pinned by
`check_dependencies.py`. Earlier R5/R7 replay-compatible source copies
with the exact same hashes are accepted by the checker. The complete
R10 checkpoint's GTC patch chain can reconstruct this dependency.

The R10 retrospective integration uses `r10-reversible-arithmetic`
checkpoint sibling with original frozen fixture plus position and direct
cost results. Its source receipt SHA256s are recorded in
`r10-replay-results.json`. This optional raw proposal reconstruction
requires the prior archive; `replay.py` is self-contained with the current
archive's stored strongest selected baseline and source gates.
