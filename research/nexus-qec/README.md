# AXIOM NEXUS-QOS quantum error correction, R1–R6

This experimental import preserves the R1–R4 implementations, the R5 source dependencies and the R6 seven-track optimizer in sibling directories. Earlier research reports describe their original runs. [R6 results](qos-nexus-qec-r6/R6-REPORT.md) and [the fleet receipt](qos-nexus-qec-r6/optimizer/fleet-receipt.json) describe the archived version. Use the commands below for this revision.

The archived R6 run reports 34 empirical evaluations and 18 deterministic receipt checks across seven tracks. The separate geometry continuation has four calls. The distance-41 result tightens a mathematical bound on the same circuit. Distance 51 uses additional resources. The direct bound of 6.300547854886302e-9 over ten million terminal memories remains above the 1e-23 target. No hardware run, universal reliability result or complete enumeration of all virtual partitions is implied.

## Verification

Run the following from this directory on Linux with Python 3.12. For the extended tests install g++, GMP development headers and the pinned packages in an isolated environment.

```sh
python verify.py
python -m pip install -r requirements.txt
python verify.py --tests
python verify.py --companions
python verify.py --archive-identity
python test_portability.py
```

The first command checks the imported files against sources.json, verifies archived optimizer anchors, recomputes rational risk aggregation and checks shard boundaries. The test option builds native code and runs isolated regression fixtures in a temporary directory. The companion option expects sibling Git checkouts at the revisions in [the research pins](../../scripts/research-project-pins.txt). It checks the kernel sources in AXIOM-GTC, the lattice and proposal code in SCIENTIA-X, the certificate vectors in APEDP and the resource evidence in MAG-GRAV. The pinned integration command at the repository root is `bash scripts/test_research_projects.sh`.

## Start a separate campaign

The [archive hashes](archives.json) identify the original deliveries. Keep the private bundles, checkpoint databases, attempt directories, large graphs, decoder tables, logs and native binaries outside Git. The R5 ZIP and R6 tarball supply the large data inputs. The preparation command accepts the local filenames as arguments, checks both full hashes and copies only the required data into a new directory. R1–R4 archives are unnecessary for this R6 run. Historical scripts that expect their original evidence directories still require the respective original archives.

```sh
python prepare.py "$RUN" "$R5_ZIP" "$R6_TARBALL"
cd "$RUN/qos-nexus-qec-r6/optimizer"
python run_all.py --parallel 2 --work-root "$RUN/checkpoints"
```

Use a new absolute directory for RUN. The output is `$RUN/checkpoints/fleet-receipt.json`. Keep the same path and sources for a restart. Rerun the same command for independent adapter revalidation or supply your independently retained per-track checkpoint hashes via `--anchors`. The archive anchors refer to the original source paths and original code. They cannot authorize a different workspace. Keep Python assertions enabled. Use only trusted adapters.

The staged controller closes locks after failed initialization, resolves installed simulation dependencies and writes fresh results outside the archived receipt. New runs therefore receive new identities. The archive's separate [lineage pilot](qos-nexus-qec-r6/lineage/README.md) demonstrates a reviewed source change. No original checkpoint was migrated or overwritten.

The portability audit compares the frozen R6 receipt's engine, dispatcher and geometry adapter source hashes against the current imported sources; the report explicitly refuses to equate a portable checkout with an authorized archive resume. The candidate companion PR matrix has a separate exact pin set (`scripts/research-pr-pins.txt`) and can be verified without changing the historical stage pin set using `python verify.py --companions --pins ../../scripts/research-pr-pins.txt`. No checkpoint databases are committed by this check.
