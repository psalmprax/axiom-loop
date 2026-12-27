# AXIOM-IR R1 — bounded clean arithmetic and reversible orchestration

Source: AXIOM-LOOP `research/consolidated-prs-20261226` head `9f7f98fc99eff686abbf71b0835f06a82af95498`. Experimental local addition; not active compiler routing, full decoder, stage merge, competition submission, or official score. The R11 full decoder remains 900 wires (840 registered + 60 scratch). Its optimistic fixed-lifetime relaxation still requires 60 and reports 29,523,085 over-capacity positions for a 49-scratch cap. No actual decoder source or lifetimes were replayed here; read the existing pinned R11 receipt rather than treating its summary as a new independent measurement.

## Implementation

- **IR-01:** `axiom_loop.ir.ff` defines irreducible polynomial-basis fields and certified bilinear multiplication into an arbitrary target, plus distinct coordinate-basis tensors. A cross-repository FF payload importer checks field arithmetic, invertible left/right/output maps, explicit tensor/hash, rank terms, concrete circuit and resource counts. `axiom_loop.ir.rev` is a typed immutable XOR/AND DAG with explicit clean compute/uncompute and once-only output effects; no dirty or measurement semantics are accepted.
- **IR-03:** `compiler.optimize` exactly minimizes CX across the fixed-order in-place/cache grammar with 0–2 clean caches. The portfolio selector considers certified candidates in disjoint sequential regions and enforces a caller-supplied occupancy + clean scratch cap. It lexicographically minimizes CCX and gates; it does not solve general overlapping lifetime allocation. Because a block restores scratch and regions are disjoint, the choices separate, giving exact optimality *within the supplied sequential candidate set*. There is no claim of global circuit optimality.
- **IR-06:** `rev.search` uses bounded Dijkstra over live-node masks and emitted-output masks. Node toggles are legal only while both dependencies remain available. Uncomputing frees the slot; recomputation is charged. Exhaustion is `INFEASIBLE`, not state-cap termination (`UNKNOWN_LIMIT`). Emitted circuits are checked by an exhaustive independent scalar evaluator. Actual allocation uses reusable lowest-free slots; the peak is computed from its trajectory, not supplied by the caller.

## Measured local results

| Study | Clean scratch | Total qubits | Gates | CCX | Evidence |
|---|---:|---:|---:|---:|---|
| Actual pinned GF4096 rank42, in-place direct grammar | 0 | 36 | 1364 | 42 | Exact ANF, 144 basis products |
| Local parity cache | 1 | 37 | 1160 | 42 | Exact ANF |
| Local parity caches | 2 | 38 | 956 | 42 | Exact ANF |
| Strong GTC R1 imported compiled GF4096 | 0 | 36 | 506 | 42 | Exact coordinate maps, ANF |
| SCIENTIA-X R1 projective candidate | 0 | 36 | 491 | 42 | Exact ANF and field basis |
| GTC R1 GF(4^6) CRT chart | 0 | 36 | 479 | 42 | Exact ANF, verified field basis maps |
| GTC/SCIENTIA-X second packed final GF4096 | 0 | 36 | **426** | 42 | Exact ANF, verified coordinate maps |
| Strong GTC R1 imported actual-coordinate GF24 | 0 | 72 | 2197 | 99 | Exact coordinate maps and ANF, 576 basis products |
| GTC final GF24 second linear | 0 | 72 | **2005** | 99 | Exact coordinate maps and ANF, 576 basis products |

Cache grammar reduces gates relative to its own unoptimized parity baseline but loses to the existing stronger GTC/SCIENTIA-X candidates. **Reject it for these imported kernels**; no claims of new rank or reduced full-decoder scratch. The frozen portfolio admits the stronger GTC/SCIENTIA-X optimized GF12 + GTC GF24 with 2,431 combined gates and 141 CCX; independently certified earlier candidates preserved for exactly these two isolated kernels. It uses no additional clean scratch in either kernel.

Clean chain pebble test: 2 scratch infeasible in exhaustive 5-state search; 3 scratch 15 gates/6 CCX with recomputation; 4 scratch 13 gates/4 CCX eager path. All 16 arbitrary input/target assignments match oracle for either feasible path. 25% scratch reduction for this four-node *constructed* graph, not the actual DQI lifetime sequence. A one-state search cap returns UNKNOWN_LIMIT. Invalid/dead dependency, missing uncompute, duplicate effect, mutated field tensor, gate, counts, source hashes and singular coordinate maps are rejected.

Cross-portfolio test: a **hypothetical** background occupancy of 49 permits two zero-scratch kernels in a nominal 840+49 layout; supplying the recorded 60-scratch peak as the background occupancy makes 49 infeasible even with these candidates. These inputs are scenario controls, not evidence that these exact blocks coincide with the worst DQI witness or that external occupancy can be reduced from 60 to 49. No narrower whole decoder emitted. Real dirty/hybrid measurement reuse requires separate restoration and branchwise phase proofs; unsupported now. Integration of all actual five peak windows, irreversible/HMR semantics, global overlapping allocator/reversible dependency extraction, source provenance and official evaluator remain open.

## Replay

```sh
python -m pytest -q tests/test_axiom_ir_r1.py
PYTHONPATH=. python scripts/research/axiom_ir_r1_study.py
PYTHONPATH=. python scripts/research/axiom_ir_r1_study.py \
  --gtc-root ../axiom-ir-gtc/docs/evidence/axiom-ir-r1 \
  --scientia-receipt ../scientia-ir/results/axiom-ir-r1/gf4096-projective-receipt.json
```

Receipts: [local](evidence/axiom-ir-r1-local.json), [cross](evidence/axiom-ir-r1-cross.json). The latter binds all nine sibling inputs by SHA-256 and exact circuit content IDs. Both receipt generators are deterministic. Cross-repo source identities and stronger candidate verification are separate from raw full-decoder validation. Six focused tests pass on Python 3.12; compileall passes. Existing integration/hosted CI and official competition not rerun here.

## Follow-up P0: five concrete R4 candidate windows and external 892-wire approach

Unlike the earlier summary-only width study, `qdc-r4-virtual.json.gz` contains every proposed candidate operation and its original event coordinate. Materialize all five candidates from `pre`, `body`, `tail` and verify their exact stored candidate hash before rewriting. `axiom_loop.ir.window` admits only identical unconditional self-inverse X/CX/CCX/Z/CZ/CCZ pairs across gates whose read/write sets prove commutation; HMR, SWAP, and every guard boundary are barriers. A separate proof replay reconstructs removal locations; mutated noncommuting and guarded cancellations are rejected. This extends an existing R4-certified candidate, not an independently reverified original DQI byte stream.

| R11 witness | R4 virtual candidate events | Removed gates | Removed CCX | Remaining CCX delta vs source |
|---:|---:|---:|---:|---:|
|112457060|29,066|122|0|+284|
|117696206|25,722|52|0|0|
|158618161|13,002|0|0|0|
|165090751|32,730|560|560|+523|
|169386551|25,766|560|560|+523|

The 1,294 removed instructions include 1,120 CCX, but the two latter windows remain more expensive than the original source in CCX. The first witness's 60 original intervals show **no delayed first physical touch** from these cancellations. All 12 ZERO-ending intervals terminate in a SWAP into registered wires 48…59, and each touches guarded phases during the allocated lifetime. This is a concrete artifact-level obstruction to simply replacing those clean scratch wires by arbitrary dirty wires: the final SWAP would need preservation of the correct logical target and restoration of the dirty state, and branchwise phase repair is required. The optimistic R11 matching alone supplies neither. No narrower whole decoder or new 49-scratch certificate results. Historical R4 source/candidate genealogy is hash-bound; full source unavailable here. R7 separately identified old offsets 112466808–112471440 (different source hash) as a potential all-scratch 12×12 region, but mapping offsets to R11 requires exact splice and prune provenance.

External primary implementation read at `https://github.com/wahyurahmaniar/Verifiable-Quantum-Circuit-Compilation` commit `b3a4ce70a669aa859218a68ee8231cabde85e36c` (Apache-2.0 plus NOTICE, third-party source bundle not included). Its 892-wire build measures P6 during forward extraction, stores classical outcome m, recomputes zero(N) at reverse node 7, and repays the measurement by conditional Z/CZ. The exact logical identity is (-1)^(mf)·(-1)^(mf)=1, valid only if the recomputed f equals the original f on all branches; this is a useful candidate architecture, not proof it transfers to R11. Other edits omit pole branches for groups 7–8, skip synthesis zero tests at folds 18–20 and truncate carry tests. Those are explicitly probabilistic approximations, not exact equivalence (zero on a strict subset does not imply zero on a full register). The reported 892-artifact cost is around 3.85777e11, distinct from R11 local core costs ~3.06e11, with different verification routes. No external build script was executed; its pinned source bundle and corresponding competition verifier are absent. Do not copy external approximate shortcuts into exact FF/REV admission or replace the incumbent.

Replay the local proof on historical materialized candidates (`PYTHONPATH=. python scripts/research/axiom_ir_r1_windows.py`). New [window receipt](evidence/axiom-ir-r1-windows.json) lists all removal pair positions, candidate input/output digests, and first-witness interval endpoint evidence. Seven focused regression tests passed.

## Follow-up P0: genuinely new local idle and projection ranges

R3 `qdc-r3-dqi-schedule.json.gz` contains all 60 forced first/last-use event positions for each of the five R11 peak windows, with the same original SHA and lifetime hash as R4. Source code of the R3 runner confirms these are inclusive endpoint positions derived from the clean lifetime scanner; first-window positions independently agree with all 60 R11 rows (end inclusive equals dirty receipt end-exclusive minus one). The following experiment uses only those known 60 start premises per window, maps original event coordinates onto the reconstructed, hash-bound R4 candidate trace and excludes existing virtual ranges from the set of physical live scratch. No other scratch is falsely initialized to zero. All source-to-candidate coordinate mappings are explicit; no external full-trace allocation claimed.

At each window, inspect 30 affine and 7 quadratic checkpoint samples (including the physical boundary of the source witness). Accept only independently verified APEDP relations and legal commuting decompute/recompute spans. For affine relations at the peak, also run the GTC virtualization algorithm with mandatory close at the original lifetime endpoint; APEDP independently verifies every transition, phase, uncompute, restoration and bound. Actual observations:

| Original witness | Independently verified checkpoints | Idle spans found | Best later span (scratch freed / emitted events) | Additional peak release on R4 prefix-only candidate |
|---:|---:|---:|---:|---:|
|112457060|3|2|2 / 8|0|
|117696206|1|0|none|0|
|158618161|0|0|none (affine peak proposals rejected)|0|
|165090751|30|29|2 / 531|2 (51→49, +178 CCX)|
|169386551|30|28|2 / 531|2 (51→49, +178 CCX)|

Two new clean release relations in the first candidate at coordinates 112456844–112456852: q885=q874 XOR q881; q887=q874. Six CX form exact decompute/recompute sandwiches, two slots clean across eight emitted operations. The later two windows each have a 531-emitted-operation idle opportunity spanning 13 original source events; six CX/no CCX. In fourth/fifth windows, stronger peak virtualization starts with q870=q856, q879=q861 and q882=q878, q898=q860 respectively; pointwise prefix candidate scratch 51→49. Prior R4 combined projection already achieved 41/40 at these same witnesses, so this is not a new best and cannot be summed with those reductions. All windows still need global overlapping-lifetime proof before claiming 889 physical width. No certified nonlinear dependency survived at an exact peak. [First receipt](evidence/axiom-ir-r1-idle.json), [five-window receipt](evidence/axiom-ir-r1-five-idle.json).

Replay with independently maintained GTC/APEDP modules available and pinned at the cooperating checkouts:

```
PYTHONPATH=.:../axiom-ir-gtc/src:../ap-ir-r1 python scripts/research/axiom_ir_r1_idle.py
PYTHONPATH=.:../axiom-ir-gtc/src:../ap-ir-r1 python scripts/research/axiom_ir_r1_five_idle.py
```

## Separate public 889-wire candidate — source architecture and local predicate idea

APEDP independently downloaded the public Matt Liston circuit, 495,618,056 bytes, SHA-256 `3c03fa53dd86be8e2ea3caa5d37597d371bc49426605a57a6ae8d31adc3c2ef3`, and its complete Apache-2.0 generator dataset [vqcc-milestone-generators-32-30740](https://www.kaggle.com/datasets/mliston/vqcc-milestone-generators-32-30740). Source archive SHA-256 `9fe082e0d22e3b95b802b0c0ba548c6798ebd869cff503446af2fb82ea11148e`. This is an external benchmark, not our R11 circuit or own result; no source scripts executed. Disclosed lineage: original Syed Asad Ali v12 DQI, ThemBones hoisted-L prefix mechanism, Liston implementation and other authors credited in generator NOTICE/README. The README reports 313.736e9 local official cost for this member; no fresh verifier invocation in this R1.

Source inspection of `generators/dqi/repo/tools/dqi_pair_v12/confluent_ext.py`: quadratic extension of GF(4096), hoisted four evaluations of Nm, in-place p=0 result in P0.hi and 24 borrowed carry bits plus 24 V3/T scratch; comment declares 888 live wires in this hoist block. Rolling flags are X-measured and phases repaid from later exact predicates. Code also declares a skipped slot-17 failure and exceptional closure condition; cannot assume universal correctness.

Concrete candidate inspired by `conj`: the two-half zero conjunction A and B normally keeps both leaf flags of A while making two leaf flags and aggregate of B. The disclosed upstream `rolling_tail.py` uses 10 inner clean wires for 12-bit `zero_xor` (11 T) and for `erase_zero_flag` via HMR+phase repayment (10 T). Instead compute A aggregate, erase A's two leaf flags with their exact phase repayment, compute B and its aggregate, use both aggregates to toggle the arbitrary target, then clear B and recompute A leaf predicates for A uncompute. Independent abstract predicate simulation proves **15→13** peak local work bits (excluding already allocated target), +42 costed operations. All 32 combinations of four Boolean predicates and target, with every measurement branch, passed: 512 incumbent/2,048 new cases; mutation with incorrect repay predicate rejected. This model assumes the published zero-test/phase contract and unchanged 12-bit inputs; not a new raw external circuit implementation or proof that this routine generates the overall 889 peak. Thus no 888-wire result. [Predicate receipt](evidence/axiom-ir-r1-external-predicate.json) includes exact source member hashes and schedules. Eight focused tests pass.

## R1.2: reset-aware external 889 audit, actual gauge bottleneck, and gauge-free bounded study

**Separate external artifact, not our R11 source.** Official Kickmix PyPI 1.0.0 runtime's `CircuitBuilder.reset` documentation specifies R as Z-basis reset to |0>; HMR measures in X, writes a classical outcome, then resets. Three official runtime fixtures demonstrate plain R opcode 18 clears 1, conditional opcode 146 with false guard retains 1 and with true guard clears it. The reset-aware scanner implements the branch-value transform `v ^= guard*v`, no phase claim, no measurement/reset deletion or external binary modification. [Official fixture results](evidence/axiom-ir-r1-reset-fixtures.json). Scanner borrows the exact conservative APEDP symbolic algebra at SHA-256 `54db1099d657ef9be0f461d9c3d89921cd64105c1a3dac15edd3b6284b6de7cc`.

Complete scan of public Liston 889-wire member SHA `3c03fa53dd86be8e2ea3caa5d37597d371bc49426605a57a6ae8d31adc3c2ef3`: 58,413,215 instructions, 840 fixed + 49 live scratch; 243,023 intervals; ledger sha256 `3f656e23bd5dfbce1b622935e6963593a827700d7349dcb46b36cb1a6ba97631`. 23,730 definite HMR and 872 definite R closures; 218,384 extra proved-zero value closures include 136,834 CX, 668 SWAP, 2 X, 40,448 guarded R, and 40,432 guarded HMR. Do not equate proved-zero value (especially guarded resets) with unitary restoration. Other interval endings are open through the final instruction. Independent interval sweep finds 2,726 peak regions covering 8,523,037 gate coordinates, including guard barriers excluded by the native scan's peak-steps counter. First peak event 12,531,792; longest contiguous region [19,887,421,20,260,468): 373,047 coordinates. No debug INFO_TAG strings in member, source motif alignment rather than tag labeling.

q888 overlaps 997 peak lifetimes (925 HMR, 7 R, 64 ZERO, one END). The 64 ZERO-ending lifetimes cover only 840 peak coordinates. Exact cancellation across 61 of these lifetimes removes 460 gates, zero CCX, clearing 835 prior peak coordinates. First example gates at 12,531,791–3: CX(880,888), CX(880,873), CX(880,888); identical first/last self-inverse CX commute through the middle. It frees q888 for this local interval only. Five longest HMR-ending lives were separately screened over the first 5,000 events with exact APEDP virtual-relation admission: one clears 20 peak coordinates, no extra CCX; four clear none. No whole artifact rewrite or new width. [Public peak receipt](evidence/axiom-ir-r1-public-liston-peak.json) includes source hash, complete peak region list, exact local cancellation pairs and prefix certificates.

### Gauge motif: 87.31% of all external peak coordinates

The decisive long-lived single flag is q874, [15,160,245,45,514,654). The actual 26 uses are final CCX zero-test target; 12 CSWAPs between carry halves q840..851 and q852..863 at 15,160,278–289; then **30,354,351 instructions with no q874 use**; inverse 12 CSWAPs 45,514,641–652; HMR q874. Static source motif matches `rolling_tail.py:gauge_prefix` and `gauge_return` within Syed-disclosed source bundle. The Liston `emit_key_prefix()` runs gauge immediately after extraction, passes `carry[:12]` as λ into `SE.forward`, then synthesis; `SE.reverse` returns λ before `gauge_return`. The single idle flag overlaps **7,441,705 of 8,523,037 peak coordinates (87.31%)**. All 840 registered wires are touched during this exact idle gap; only the 12 high carry bits q852..863 and flag q874 are untouched. Thus no untouched registered parking bit. The largest peak includes 24 long carry, 24 temporary HMR-ending word bits and q874, not the earlier `conj` flag scaffold. Predicate pebbling is not proven to address this global bottleneck.

For arbitrary nonzero carry `(a,b)`, source gauge sends `(x,0)` and `(0,x)` for each x≠0 to identical normalized `(x,0)` while distinct flag values preserve reversibility. All 4,095 collisions checked. The exact count of possible nonzero carry inputs is 2²⁴−1; normalized low-half nonzero pairs number 4,095×4,096: a 4,095-state deficit. Hence no universal injective 24-bit representation with that low-half-nonzero constraint exists without a distinguishing side witness or restricted reachable-domain proof. Simply HMR-dropping the flag cannot preserve coherent distinction of the collision pairs; per-outcome branch amplitudes map two basis inputs to one output basis direction. The public source already recompenses flag phase after inverse swap; this does not supply early reconstruction. [Gauge receipt](evidence/axiom-ir-r1-public-gauge.json) includes exact source member hashes, all 26 physical operations, untouched set, coverage and exhaustive collision count. The obstruction does not assert that both pairs are reachable for the actual legal decoder domain.

### Gauge-free route and projective arithmetic alternative

A bounded independent value-level model preserves the original two carry words while routing a selected read-only value λ = low if nonzero else high. Exact XOR product into an arbitrary target: target XOR low×coefficient XOR (zero(low)·high×coefficient). All 240 nonzero GF4 pair/coeff/target cases and 480 HMR repayment branches verify; mutated low (e.g. low=1 XOR 1→0) changes the chart predicate and fails reconstruction. This transient scheme needs a flag plus ten inner zero-test work bits, 21 T-like compute/phase-repayment before controlled arithmetic, and cannot be placed inside a 48-live-wire region without a separate allocator plan. It is not a drop-in for operations mutating selected λ: source Pass swaps n,d roles across 33 heads (odd), then selected physical λ evolves via F3–F10 and synthesis into a component of N/D; the original low value is not available until reverse.

A more fundamental path is projective covariance rather than forcing a nonzero coordinate in a fixed carry half. Independent re-expression of SE F1–F10 word equations with scale-tag checker shows PA triplet homogeneous λ¹, PB triplet λ⁻¹, normalized quotients λ⁰, all N/D output coefficient values λ¹; source synthesis prefix linear N/T plus D multiplied by unscaled head also preserves this degree by induction. All 768 GF4 exhaustive scale/input cases and 128 modeled GF4096 33-head cases verify. Thus a normalized value model can choose λ=1 and retain original carry untouched *if* mutable λ word is eliminated or virtualized. But model projective compression shows 203 unique normalized outputs from 256 generated GF4 inputs (53 collisions; 67 D2=0 outputs); fixed D2-monification and discarding old state is not generally injective. The actual legal-domain/contextual distinction, retained classical HMR obligations, physical variable word allocation, output scale cancellation at the key phase measurement and independent restoration remain unproved. No approximate chart bit deletion, no new 888 width. [Gauge-free study](evidence/axiom-ir-r1-gauge-free-study.json).

Replay (official PyPI runtime supplied separately):

```
g++ -O3 -std=c++17 -I ../ap-ir-r1/apedp_dyn scripts/native/axiom_ir_reset_lifetimes.cpp -o /tmp/axiom-ir-reset-lifetimes
PYTHONPATH=<kickmix-install> python scripts/research/axiom_ir_reset_fixture.py /tmp/axiom-ir-reset-lifetimes /tmp/reset-fixtures.json
/tmp/axiom-ir-reset-lifetimes <public-Liston.kmb> /tmp/liston-clean-lifetimes.tsv
PYTHONPATH=.:scripts/research:../axiom-ir-gtc/src:../ap-ir-r1 python scripts/research/axiom_ir_public_liston_peak.py <public-Liston.kmb> /tmp/liston-clean-lifetimes.tsv /tmp/peak.json
PYTHONPATH=.:scripts/research python scripts/research/axiom_ir_public_gauge.py <public-Liston.kmb> /tmp/peak.json <public-generator.zip> /tmp/gauge.json
PYTHONPATH=. python scripts/research/axiom_ir_gauge_free_study.py <public-generator.zip> /tmp/gauge-free.json
```

Nine focused tests and compileall pass. No GitHub push, external artifact modification, competition submission or full official scoring performed by this workstream.

## R2: Exact joint virtual windows and bounded projective phase consumer

### Regional arithmetic portfolio

New independently certified GTC R2 exact arbitrary-target payloads are imported through the same independent FF basis and ANF admission as R1.2. The existing R1.2 frozen receipt remains unchanged. The [R2 cross receipt](evidence/axiom-ir-r2-cross.json) verifies the new 412-gate GF(4096) (370 CX, 42 CCX) and 1,859-gate GF(2²⁴) (1,760 CX, 99 CCX) kernels. Their sequential isolated sum is **2,271 gates**, 160 fewer (6.58%) than 2,431 in R1.2, unchanged additional scratch and CCX count. Hypothetical 49-scratch ambient selection succeeds; historical 60-scratch ambient control still does not. This does not emit a full decoder.

### Joint virtual prefix study on the actual external 889-wire binary

Use the reset-aware scanner TSV (exact SHA-256 `3f656e23bd5dfbce1b622935e6963593a827700d7349dcb46b36cb1a6ba97631`) and the R1.2 peak receipt, not inferred clean premises. For each of the ten longest recorded 49-scratch peak regions, derive the 24 fresh helper-bank lifetimes (q864..888 except q874), reconstruct up to 20,000 prefix events, and open all certified clean starts jointly. GTC's virtual proposer uses 64-term bound; independent APEDP signed Boolean simulation verifies each joint transition, support, phase, dependency order and materialization at the end. Any HMR encountered must be preserved verbatim with restored operands; none occur in these ten selected prefixes. No HMR is removed. An independent APEDP agent re-read all ten raw windows and checked the exact source start premises, independently derived profile union/max, compared costs and rejected omitted-premise mutation.

Across ten disjoint peak regions, **691 distinct source peak coordinates** relieved, **6,822 summed wire-event coordinates**, maximum simultaneous 24 virtual wires at certain boundaries (source pointwise 49→25; not a new whole-window physical width), longest contiguous relief 269 coordinates. The longest region at source 19887421 has 20 coordinates with 24 joint releases and 71 with 6, total 91 distinct, 906 wire-event coordinates. Total ten-prefix added instructions 74, **zero added CCX**. These exact local relations cover only 691/8,523,037 peak coordinates (0.0081%) of the whole source. Full source and emitted-event allocation are not proved. [R2 joint receipt](evidence/axiom-ir-r2-public-joint.json) contains each half-open source range, union, joint histogram, signed relation digest and explicit endpoint restoration.

### Chart-free root and masked-field-value phase — exact but not a competitive drop-in

Source `scan10.py` has root predicate on the locator and masked parity of a value. The prior SE word-level common scale alone does **not** make every phase invariant. Let original nonzero carry pair be `(a,b)`, scale `λ=a if a≠0 else b`, independent read-only unscaled locator `d` and value `k`. For a masked cell, `D=λd` implies `D=0 iff d=0`. If the value has scale degree `e`, the desired phase is `(-1)^([d=0]·parity(mask & λ^e k))`. Only `e=0` permits simply dropping λ. For `e=1,2` use characteristic-two linearity (square is Frobenius) to write `λ^e k = a^e k XOR [a=0] b^e k`. This computes the phase directly without a retained gauge/chart bit. Counterexamples in both GF4 and GF8 reject substituting scale degree zero for nonzero. The tested model holds all four m-bit words on separate existing input wires; no new clean or dirty wire is allocated. Nonzero carry is the original scale premise; zero carry is not asserted accepted by source. APEDP's separate legal-prefix experiment also falsified the previous missing-high-MSB marker premise, and its extended 512-case legal panel gives full degree-two feature affine rank on ordinary high and paired carry states. This conditional marker must not be used for actual decoder promotion.

Three exact implementations were compared: expanded Boolean ANF phase, factored negative-control root and zero-low branch with invertible mask-specific field pairing, and shared dirty conjunction echo. The latter computes the conjunction into an existing inactive dirty bit, phases all bilinear terms, toggles it back, and repeats the diagonal terms. Unknown dirty initial value cancels and all inputs restore. The high-branch pairing is split into two groups to guarantee a distinct borrowed bit not in each group's support. Independent APEDP signed-ANF checks and exhaustive independent state/phase oracle pass **264,960** assignments for the three circuits across GF4/GF8, all nonzero masks and degrees 0,1,2. Missing final gate and incorrect scale negative controls reject. Independent APEDP separate-agent full GF8 echo replay additionally confirms all 21 masks/degrees × 4,096 assignments (86,016 exact), four GF4096 shared dirty macros by ANF, and nine finite 48-bit panels of 256 inputs each; omitted gate rejected. Aggregate gate counts for the nonzero-scale degrees:

| Field, scale degree | Expanded | Factored | Shared dirty echo |
|---|---:|---:|---:|
| GF4, 1 | 2,848 | 444 | 162 |
| GF4, 2 | 2,848 | 442 | 160 |
| GF8, 1 | 93,204 | 2,414 | 734 |
| GF8, 2 | 93,204 | 2,424 | 744 |

At GF4096, independent exact arbitrary-input APEDP ANF verifies the 13/14/26 positive-control phase primitives and the shared 12/24-control dirty conjunction echo macros; verifies all sampled invertible mask transforms. Factored degree 1/2 direct implementation requires 5,568 CCX per masked cell; shared echo reduces to **432 CCX + 48 CCZ** (plus X/CX, 574–672 total depending on mask/degree), with no extra scratch. Degree0 shared echo is 80 CCX plus X/CZ, 106–128 total for sampled masks. This is still very costly versus source scan's reported 11 T-like cost for the already-computed scaled-value point cell. The latter comparison is **not matched layout/semantics and not a speed improvement**: we have not established actual outer/finish degree conversion, independent word allocation or all later HMR phase payments under modified coordinates. The GF4096 structured macros are exact, but whole exponentially-expanded 48-bit polynomial is not replayed. A competitive full gauge-free decoder or 888-wire result is not established. [R2 phase receipt](evidence/axiom-ir-r2-phase-consumer.json) binds disclosed source files and separate cases. No external source compiler executed.

Replay from repository root with cooperating local checkouts available:

```
PYTHONPATH=.:../axiom-ir-gtc/src:../ap-ir-r1:scripts/research python scripts/research/axiom_ir_r2_public_joint.py <public-Liston.kmb> <reset-aware-lifetimes.tsv> docs/evidence/axiom-ir-r1-public-liston-peak.json /tmp/r2-joint.json
PYTHONPATH=.:../ap-ir-r1 python scripts/research/axiom_ir_r2_phase_consumer.py <public-generator.zip> /tmp/r2-phase.json
PYTHONPATH=. python scripts/research/axiom_ir_r2_cross.py ../axiom-ir-gtc/docs/evidence/axiom-ir-r1 ../axiom-ir-gtc/docs/evidence/axiom-ir-r2 /tmp/r2-cross.json
PYTHONPATH=. python -m pytest -q tests/test_axiom_ir_r1.py tests/test_axiom_ir_r2.py
```

14 focused tests pass. No edited whole external artifact, internal 889, external 888, competition score, GitHub push or merge is claimed.
