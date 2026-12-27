# AXIOM first-principles R5 checkpoint

`AXIOM-FIRST-PRINCIPLES-R5-public-checkpoint.zip` is the sanitized public counterpart of the consolidated research archive. SHA-256:

```
2f39c28d796392789888de0341261fedfa3481f42817524dfa36b6f5588ac572
```

The ZIP includes cumulative patch inputs for LOOP, GTC, SCIENTIA-X and APEDP, independent receipts, and standalone photon, joint compiler and QEC audits. Its internal manifest was replayed successfully; the archive was inspected for obvious credential/private-path patterns before inclusion. Internal absolute path prefixes in failed harness traces were sanitized; source patches and numeric evidence are unchanged. The original private counterpart is not committed. Its patch and receipt scope is research; it is not an executable product bundle, a hardware or official competition result, or a claim of general quantum advantage. Apply its patches only to the specified original base, not twice on a current branch.

## Stage-ready integration

The public stage base `3db7825c90625502ae99517614ab6a18bd74a071` was an ancestor of consolidated research `9f7f98fc99eff686abbf71b0835f06a82af95498` (16 commits ahead, zero stage-only). The candidate advances from stage through that existing research branch and replays all eight cumulative R5 LOOP patches without conflicts. Replayed LOOP R5 tree before packaging is `2158e31c415c755fea4e1eff34ce1d5d79c4046f`, exactly the archived tree. The standalone joint phase/permutation compiler and photonic occupation prototypes are additionally retained as opt-in research modules, not injected into core execution/simulator paths. See `research/r5-integrated/README.md` and `research/r5-photon/README.md`.

The prepared candidate was tested locally with the matching R5 GTC/SCIENTIA-X/APEDP checkouts: 7 reversible designer/pipeline, 11 virtual portfolio regressions, 6 joint phase/permutation compiler, and 16 photon/connected-ring methods passed. The independent integrated verifier replayed all nine frozen mixed/control/connected circuit receipts, including 64 and 128 wires. External hosted CI and remote stage publication are not implied by these local checks.
