# AXIOM-IR R3 validation, 28 December 2026

The complete decoder saves 444 unconditional CX instructions. It still uses **900 qubits** and 317,271 static Toffoli-like gates. Keep the existing competition submission. The result with the largest implications for redesign is a lower bound on how many source lifetimes must change.

## How much of the decoder must change?

The registered interface uses 840 wires. To reach 889, at most 49 dedicated scratch wires may be live at once. Two native scans produced byte-identical ledgers of 33,959 half-open scratch intervals. We tested both dedicated scratch and an optimistic model that also allows free instantaneous borrowing from 69,352 proven-zero registered gaps.

| Scratch cap | Total width | Minimum intervals to disturb | With optimistic borrowing |
|---:|---:|---:|---:|
| 60 | 900 | 0 | 0 |
| 59 | 899 | 115 | 115 |
| 54 | 894 | 761 | 761 |
| 49 | 889 | 1,418 | 1,418 |

A disturbed interval could be shortened, split, moved, recomputed or eliminated. For a lower bound, allow it to disappear at zero cost. At the 49-slot cap, a certificate selects 138 coordinates hitting 8,180 distinct lifetimes. At most 6,762 of these can retain their original occupancy, counting even the extra permitted capacity at those coordinates. A lifetime spanning several selected points counts only once among the 8,180. The difference is 1,418. A separate greedy construction drops exactly that many intervals and a sweep verifies every remaining capacity constraint. Both witnesses appear in [pressure.json](evidence/axiom-ir-r3/pressure.json). The checker uses integer arithmetic. We also compared it to enumeration on 120 small randomized instances.

This is exact for deleting whole intervals from this ledger. A real rewrite still has to implement every value, phase and reset. Representations that change the schedule or interface can change the ledger. The certificate gives no architecture-independent impossibility result.

### Five high-pressure windows

We remapped all five source coordinates through the 444 deletions. The projection column uses the prior affine dependency method. The prefix column gives the best point in four additional virtual-prefix searches per window. Counts are on source coordinates, conditional on the original clean-start premises.

| Candidate index | Original scratch | Projection | Best prefix | Lowest window peak |
|---:|---:|---:|---:|---:|
| 112457060 | 60 | 49 | 45 | 60 |
| 117696206 | 60 | 54 | 54 | 60 |
| 158617735 | 60 | 54 | 54 | 60 |
| 165090319 | 60 | 41 | 51 | 60 |
| 169386107 | 60 | 40 | 51 | 60 |

All 20 prefix rewrites passed local relation replay. The 45-slot point adds 28,173 Toffoli-like gates in its window. We left the rewrites out of the full candidate. Outside the union of the five windows, 39,713,814 source positions still exceed 49 and 26,426,611 still require 60. The earliest remaining peak is 112483782. Replacing only these five windows while preserving all exterior lifetimes cannot lower the global peak. A broader rewrite must change the lifetime structure across repeated regions.

The all-position sweep counts 26,446,811 peak positions. The native scan skips 421,828 push/pop positions at peak, accounting for its 26,024,983 count. See [window summary](evidence/axiom-ir-r3/windows-summary.json) and [native scan](evidence/axiom-ir-r3/candidate-scan.json).

## Complete candidate and acceptance

Only the commuting-CX pass changed the full binary. The proposer searches unconditional CX runs, using every other opcode as a barrier. A second traversal verifies matching operands, no intervening target-control conflicts, guard nesting and disjoint deletion indices. Each pair commutes together and cancels. The splice checks retained columns against the input. [The receipt](evidence/axiom-ir-r3/cancellation.json) binds the source, candidate and [deletion indices](evidence/axiom-ir-r3/proof.tsv).

| Quantity | R11 input | R3 candidate |
|---|---:|---:|
| Instructions | 170,109,031 | 170,108,587 |
| Static Toffoli-like gates | 317,271 | 317,271 |
| Qubits | 900 | 900 |

| Simulator receipt | Shots | Value or restoration errors | Phase errors | Upper error bound |
|---|---:|---:|---:|---:|
| [A](evidence/axiom-ir-r3/receipt-A.json) | 102,400 | 1 | 0 | 0.00091042 |
| [B](evidence/axiom-ir-r3/receipt-B.json) | 102,400 | 2 | 0 | 0.00094882 |

Both bounds pass the official simulator-core threshold of 1/16 at log2 delta −128 using full parameters. The checkpoint adapter calls the official verifier's batch function serially, then computes the reported components with its statistical functions. All three affected batches were [replayed on R11](evidence/axiom-ir-r3/matched-batches.json) with identical shot and simulator seeds. Every aggregate error count and Toffoli count matched. Each batch saved 909,312 executed CX operations across 2,048 shots. This checks aggregate counts only. The paired batches were selected after observing errors and give no blind evidence of superiority.

A separate reaction-depth call on the full candidate raised std::bad_alloc with a 5,400,000 KiB virtual memory limit. The official end-to-end CLI, reaction depth, a narrower decoder, and leaderboard verification remain open. No competition score improvement is claimed.

## Research objectives

| ID | R3 implementation and measured limit |
|---|---|
| IR-01 | Typed FF and REV remain in use. LOOP and APEDP enforce exact input, output, target, scratch and bank metadata. |
| IR-02 | Replayed the existing GF(2¹²) and GF(2²⁴) payloads, including coordinate maps, basis products and signed execution. |
| IR-03 | A SciPy HiGHS mixed-integer solver selects implementations and start times together, constrains scratch across all jobs and preserves shared-wire order. It minimizes Toffoli-like count, then gates, then scratch. Independent replay checks the emitted stream. Finite, clean, unitary jobs only. |
| IR-04 | Five remapped windows, 25 local proposals, and a complete-ledger obstruction above. Architectural redesign remains open. |
| IR-05 | APEDP verifies choices against reference jobs and rechecks placement, signed phase, slot reuse, costs and output. Eighteen randomized scheduling cases and nine overlap cases agree with enumeration. The twelve existing Omega Lean files passed locally with Lean 4.24.0. R3 and the full decoder have no new Lean proof. |
| IR-06 | Balanced checkpointing handles single-output chains beyond bounded state search. A 64-node chain used seven slots and 1,459 actions and passed all 16 logical assignments. Arbitrary DAG search remains bounded. |
| IR-07 | Full 900-wire candidate and two simulator-core receipts above. |
| IR-08 | Independently checked 36 Frobenius powers, including identities. Best greedy lowerings used 515 and 2,296 gates against 412 and 1,859. The joint two-job panel selected the incumbents, 141 CCX in 2,271 gates with zero local scratch. The 99-CCX product remains unbeaten. |
| IR-09 | Adaptive policy experiment below. No automatic compiler update. |
| IR-10 | Bounded equality search records rank-one rewrites. LOOP replays each transition as a polynomial identity, then APEDP checks the lowered circuit. The restricted grammar found no outgoing improvement on either field decomposition. General congruence closure and a full e-graph remain open. |
| IR-11 | Experimental TN handles one binary contraction, POLY canonical square-free bilinear outputs, and SYMP the CNOT subgroup. Arbitrary tensor networks, polynomials and Clifford synthesis remain open. |
| IR-12 | Two transfer examples ran through the same pipeline. A product of two subset parities fell from six CCX to one CCX and six CX. Binary convolution retained nine CCX. Wider domain transfer remains untested. |
| IR-13 | All six integer flattenings have a full-size minor of determinant ±1. These specific lifts retain full flattening rank modulo every prime. This diagnostic gives no general tensor rank result or new arithmetic geometry theorem. |

See the [field and transfer panel](evidence/axiom-ir-r3/panel.json). The finite solver's status is scoped to the supplied jobs and candidate start sets. APEDP verifies feasibility and semantics, while optimality relies on the solver. Time limits return UNKNOWN. The legacy sequential estimator retains hypothetical occupancy for historical studies and marks its width unverified.

### Adaptive search

Each arm has a two-second process CPU cap per seed, including generation, training where applicable, search, updates and final symbolic replay. Actual time varies. The initial 54 generated cases favored adaptation, with 13,996 Toffoli-like gates against 14,748 for the best single policy. A repeat on 54 new cases added a fixed round-robin portfolio. It won all three seeds, totaling 13,688 against 14,124 for adaptation. Both panels are development experiments. Online updates reuse outcomes within the workload. There is no independent blind holdout. See [timings and totals](evidence/axiom-ir-r3/policy-summary.json).

## Integration findings

| Findings | Disposition |
|---|---|
| S01–S03 | Restored the missing MAG-GRAV modules and tests. The live runner checks clean companion commits against [four immutable pins](../scripts/research-project-pins.txt). The 11 collection errors disappeared. |
| S04–S05 | Contradictory FF contracts now fail in both implementations. Mutation tests cover bank order, missing outputs, boolean scratch, floating widths and target initialization. |
| S06–S07 | The new joint path derives scratch lifetimes from actual gates. The complete DQI bound uses scanner data. Measurement-aware global synthesis remains open. |
| S08 | Live CI includes IR, virtual portfolio and reversible designer tests and runs companion tests in separate processes. Frozen historical CI excludes these suites. |
| S09 | Hosted verification remains unresolved. Sampled companion jobs reported zero steps and HTTP 404 BlobNotFound on log retrieval. Cause unknown. |
| S10 | Two simulator-core checks passed at 900 wires. The 889-wire acceptance gate stays closed. |

### Local test record

The strict live runner passed 237 LOOP, 27 GTC, 27 SCIENTIA-X, 35 APEDP and 27 MAG-GRAV tests. The historical runner completed with 323 passes and four skips. Rebuilding the current GTC native library and retrying those cases separately passed the three query-transfer tests. Native rewind was still unavailable. The broader APEDP selection passed 350 tests and MAG-GRAV passed 74 metrology tests. These selections overlap. No total of unique tests is inferred.

## Reproduction

Use clean sibling checkouts at the research pins. Use Python 3.12 with the CPU test dependencies in the workflow. From the LOOP root run the following commands. The private competition input and simulator are excluded. Match the input SHA-256 from the cancellation receipt. Use a fresh writable output directory.

```bash
bash scripts/test_research_projects.sh
bash scripts/test_projects.sh
export PYTHONPATH="$PWD:$PWD/../axiom-gtc/src:$PWD/../non-neural-program-search/src:$PWD/../science:$PWD/../mag-grav"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
r=scripts/research
python "$r/axiom_ir_r3_panel.py" ../axiom-gtc/docs/evidence/axiom-ir-r2 "$out/panel.json"
python "$r/axiom_ir_r3_policy.py" "$out/repeat.json" --seeds 731 1199 3851
python "$r/axiom_ir_r3_cancel.py" "$source" "$out/candidate.kmb" "$out/proof.tsv"
g++ -O3 -std=c++17 -I ../science/apedp_dyn scripts/native/omega_global_idle.cpp -o "$out/idle"
"$out/idle" "$out/candidate.kmb" "$out/candidate.tsv" "$out/drops.tsv" "$out/idle.tsv"
python "$r/axiom_ir_r3_pressure.py" "$out/candidate.tsv" "$out/idle.tsv" "$out/pressure.json"
python "$r/omega_qdc4_projection.py" "$out/candidate.kmb" "$out/candidate.tsv" "$out/projections.json" 112457060 117696206 158617735 165090319 169386107
python "$r/axiom_ir_r3_windows.py" "$out/candidate.kmb" "$out/candidate.tsv" "$out/proof.tsv" "$out/windows.json"
for s in A B; do
    PYTHONPATH="" "$python313" "$r/omega_r9_official_dqi.py" "$official" "$out/candidate.kmb" "$out/checkpoint-$s.json" "$out/receipt-$s.json" --salt "ir3-$s-20261228"
done
PYTHONPATH="" "$python313" "$r/axiom_ir_r3_pair.py" "$official" "$out/checkpoint-A.json" "$source" "$out/paired-A0.json" --failure-index 0
for i in 0 1; do
    PYTHONPATH="" "$python313" "$r/axiom_ir_r3_pair.py" "$official" "$out/checkpoint-B.json" "$source" "$out/paired-B$i.json" --failure-index "$i"
done
```

Set `source` to the input KMB, `out` to the fresh directory, `python313` to a compatible Python 3.13 interpreter and `official` to the competition root containing the original verifier and Kickmix. Timing-based trial counts can vary by machine. The pressure witness indices refer to zero-based rows of the exact native TSV.
