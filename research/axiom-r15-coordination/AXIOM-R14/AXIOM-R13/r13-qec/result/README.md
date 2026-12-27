# R13: parallel logical parity compilation with real observed syndrome extraction

A first-principles continuation of actual frozen R12 64-data/12-logical CSS synthetic 78-phase layer. The code and phase exponents are unchanged. This package uses real *simulated physical circuits* for verified cat-state extraction; no physical quantum hardware was accessed.

## The missing connection

The geometry of logical parity incidence is simultaneously a graph-coloring problem and a noise-exposure problem. Each of the 12 minimum logical-Z representatives has a private physical pivot. The commuting bank of 86 CNOTs is a bipartite graph between nonpivot controls and private parity pivots. Complete it with dummy edges to a regular bipartite multigraph of degree Δ, iteratively remove a perfect matching, discard dummy edges. Δ physical two-qubit time layers is optimal **for those bank edges**. We obtain 8 layers per bank, not a proof of globally minimal circuit depth.

The 66 logical pairs are the edges of K12; a circle factorization covers all edges in 11 disjoint perfect matchings. Simultaneously compute six pair parities, apply their six P8 phases, undo. The 12 singles act simultaneously. Total 8+1+33+8 = 50 ticks. The alternative portfolio groups private pivots into anchor chains and applies disjoint intergroup matchings. Six seeds for each of sizes 1,2,3,4,6,12 (36 predeclared candidates) are exact-noise-scored. The winning size1 route intentionally spends more CNOTs to reduce overall idle exposure.

| Actual 78-phase circuit | Two-qubit gates | P8 | Ticks | All gate + idle sites |
|---|---:|---:|---:|---:|
| R11 shared ASAP |850|78|841|52,974|
| R12 private chart ASAP |304|78|112|6,864|
| R12 anchor chain ASAP |249|78|88|5,383|
| R13 matching chart |304|78|50|2,896|

R13 depth -43.18%, actual noise opportunities -46.20% vs R12 anchor, but +22.1% CNOTs. A 249-CNOT group12 candidate also attains 50 ticks with slightly worse nominal failure; retains an important gate-cost tradeoff.

## Full one-location Pauli census and observed decoder

Noise is independent post-operation uniform Pauli (15 branches per CX; 3 per P8 or physical data idle). Every idle on every unoccupied data wire at each layer boundary is counted. P8 is one native phase operation. No hidden final syndrome. The circuit is followed by the frozen R9 **physical** verified-cat extraction: actual P0, H, CX/CZ, MX/MZ, active-ancilla/data idle, reported bit flip, pre-coupling verification flags and retry, three repeated *observed* full syndromes, physical Pauli correction. The actual R9 check basis, optimized flags and group8 schedule are provided. Existing radius-two syndrome dictionary (18,337) is locked. The new decoder is generated only from the declared circuit and does not receive actual fault labels at runtime.

Backward propagation tracks output x,z and the set of P8 XOR flips. Relative phase on logical t is exactly the sum of -2a times affected logical parities (modulo global constant), expanded as a degree≤2 Boolean polynomial modulo8. A Pauli correction can remove the phase only when every nonzero term is 4 times one logical bit; otherwise the residual is a non-Pauli logical phase and counts as failure. For Pauli-effective cases the quotient label includes output x,z and those logical-Z corrections. Nontrivial logical permutation or phase counts as failure, not merely recovery to an arbitrary codeword. Correction dictionary for previously uncovered syndromes uses the maximum weighted branch class (equal location error probability, each CX branch weight1 and each single-wire branch weight5, common denominator15). Unknown syndrome aborts. The MAP version may turn some formerly abstaining ambiguous cases into silent logical wrong answers: **not a blanket fault-tolerance guarantee**.

| Exact modeled single-fault failure coefficient per p | Locked radius2 | Circuit-specialized MAP |
|---|---:|---:|
| R11 shared ASAP |31,838.333|31,678.667|
| R12 anchor ASAP |2,167.667|797.867|
| R13 matching chart |1,255.467|445.933|

The selected R13 enumerates all 12,336 physical fault branches: 8,547 exact restored; 895 wrong Pauli logical, 2,894 non-Pauli logical, no abstentions; 428 extra observed syndrome entries. Because branch probabilities differ by location type, the equivalent failure coefficient is 445.933, 44.11% below R12 with the same specialized decoder. Locked low-radius table remains unchanged.

## Physical extraction path and bounds

For clean input, one extraction-only fault is covered by the inherited R9 local verified-cat spread argument and its observed any3 temporal protocol (not strict zero residual on every fault). No changes made to R9's proof or elementary locations. For one logical-layer fault, extraction is clean and measures exactly its syndrome even when logical phase is corrupted, so selected correction is the observed decoder's response. Independently simulated full physical extraction for sampled gate, idle and P8 output errors, including exact successes, ambiguous logical failures, explicit aborts on baseline, and actual randomly injected extraction-only faults. The R13 MAP selection's 120 actual runs all had the expected outcomes: 48 correct gate-layer cases, 24 logical failure controls, 48 extraction-only trajectories contained within radius2 (48 faults fired). R12 anchor: 144 expected outcomes incl 24 explicit abstentions. In each actual clean extraction, decoder saw three measured syndrome reports, not a terminal syndrome oracle. Direct independent computational-basis trajectories cross-check the full residual phase and permutation for sampled selected fault records (200 records / 1,200 probes); all 4,096 logical branches and 128 affine CSS support probes tested.

A good output means exact logical action with residual Pauli class equivalent to physical weight≤2. For clean input, extraction-only single-fault containment follows the R9 proof; when one gate-layer error occurs, logical classification must be exact. Upper bound charges all ≥2-location events as failure or abort, not as successful logical recovery. Adaptive second-fault horizon tightened without assumption of fixed path: at most one earlier fault gives at most one flagged retry and one faulty full round. Six full reports have ≥5 clean, split into ≤2 stable segments, so one segment gives three equal readings. Hence before a second fault, at most 6*18,329 + 2,600 +64 =112,638 extraction/physical recovery opportunities; all second events covered by this prefix bound. The union of distinct location pairs gives a conservative upper tail, padded no-other-event gives a lower bound. At common independent p=1e-8:

| Circuit | Lower | Upper |
|---|---:|---:|
| R12 anchor + same specialized MAP |7.9693e-6|8.6751e-6|
| R13 matching + specialized MAP |4.4542e-6|5.1267e-6|

R13 upper 35.67% below same-specialized R12 lower; 76.32% below R12's frozen radius2 lower. Phase-heavy and idle-heavy modeled profiles also show nonoverlapping improvement against same-specialized R12. Gate-heavy and p=1e-7 bounds overlap, so universal superiority not established. R9 extraction physical resources remain dominant and unchanged. Numbers are bounds in specified ideal gate/noise simulator, not hardware logical error measurements or universal threshold.

## New impossibility witness: why current gates cannot be made fault tolerant by better decoding alone

Every one of 78 P8 operations has an invisible, single-site Z fault after it. The bank reverses this Z to a nontrivial logical Z mask. The resulting syndrome is zero and the clean/faulty observed syndrome record is identical. In the actual R12 anchored circuit, P8 tick75, pivot31, postgate Z yields physical Z mask 18371038721425472 and three observed full syndromes [0,0,0], same as clean. On logical basis label256 a relative sign of -1 differs from the clean path (verified physical computational-basis trajectory). Thus **no syndrome-only Pauli decoder can correct both clean and faulty trajectories**; this is a constructive obstruction for this parity-gadget architecture, not a no-go theorem for quantum computation. All 78 invisible branches are enumerated and tested for selected R13. With uniform single-wire Pauli branch probabilities, at least 26 equivalent failure locations remain from these alone. To reach true fault-tolerant logical gates, an architecture must stop putting an unverified single physical P8 directly on exposed logical parity: investigate protected encoded injection and distillation, qualified by full physical fault tests. Do not claim these are implemented here.

Other boundaries: clean encoded input only for composite logical layer contract. Arbitrary pre-existing input errors, two gate-layer faults, mixed layer/extraction fault pairs, leakage, coherent errors and arbitrary correlated noise not certified; all two-location outcomes conservatively charged. No physical hardware, no device-calibrated data, no threshold, no universal quantum advantage. R12 CNOT-only perfect-syndrome benchmark is preserved and is **not** numerically directly comparable to the fuller R13 model.

## Reproduce

Python 3; frozen R9 extraction sources and actual R12 data included. Exact R9 source archive SHA256 8a0ef0e49782cd626727e5a815c3ef85108fd15bf7a52a68e0947aa7a23effd5 and R12 SHA256 6d85743f81ff8959537dd5d0334eaca77fe1d58c3743dc8e8310474edf4f28b4; both manifests verified before extraction. No GitHub writes.
```
python observed_phase.py
python parallel_chart.py
python compare.py
python conservative_decoder.py
python -m unittest -v test_r13.py
```

### R13 safety-oriented admission guard (recommended default)

The optional MAP table trades rejection for throughput, and sometimes silently accepts the wrong logical result. A stricter variant admits a new syndrome only when **every** modeled one-location branch yielding that syndrome has the same Pauli-correctable class. If any branch has an incompatible or non-Pauli logical action, it remains an explicit abstention. The frozen low-weight table is preserved, including its limitations for arbitrary gate-layer faults. R13 admits 126 unambiguous classes and leaves 302 ambiguous high-syndrome classes unadmitted. Exactly restored branch count 5,528→7,344, abstentions 3,502→1,686, wrong-Pauli/non-Pauli logical branch counts unchanged (831/2,475). Thus no added silent logical failures relative to the locked table under this one-location model. Equivalent bad location sum 737.6 vs 1,243.533 for R12 with the same conservative guard. At p=1e-8 the R13 upper 8.0434e-6 is **35.24% below** the R12 guarded lower 1.24207e-5. Additional 144 actual physical observed-extraction runs met expected outcomes incl 24 rejected ambiguous cases and 48 extraction-only contained. This stricter dictionary is `parallel-safe-decoder.json`; the MAP table is a research comparison, not default. The conservative guard is only a single-location certificate: additional faults can create ambiguities outside this declared model.
