# R15: exact transversal obstruction, reusable phase-domain resources, and compact physical terminal detector

Three first-principles results on the actual frozen 64-data/12-logical CSS code. The underlying code masks and R14 baseline are preserved. All claims concern specified independent stochastic Pauli-location models, not physical hardware or a threshold. No remote writes.

## 1. Exact mod8 obstruction (not a numerical search)

On the 32-bit CSS support coordinates (20 independent X stabilizer rows plus 12 logical X rows), each physical basis bit is the XOR parity of its incidence column. A physical single-wire diagonal phase P8(a_j) contributes a_j to its singleton polynomial coefficient, -2a_j to each pair, and 4a_j to each triple, all modulo8; higher terms vanish. Consequently a signed arbitrary physical transversal phase is exactly a linear congruence system of 5,488 rows and 64 variables over Z/8, not a heuristic parity chart.

The solution routine performs exact unit-pivot elimination mod8, then reduces remaining even rows mod4 and mod2, retaining explicit original-row combination contradiction witnesses. A witness has original combined LHS coefficients divisible by its divisor but combined desired RHS not divisible. All recorded witnesses are independently checked against the original integer rows.

* All 78 actual logical parity-phase targets infeasible, and the sum of all 78 also infeasible.
* Across all 78 masks and all seven nonzero exponents (546 cases), exactly the 78 exponent4 logical Pauli Z targets are feasible. 468 explicit obstruction witnesses.
* For **all** physical transversal P8 products preserving code support and stabilizer invariance, the homogeneous module has 20 pivots mod8, 44 mod4, no free variables; cardinality 2^44. The 44 independent order-two physical generators each map to logical polynomials containing only singleton coefficient4. Image rank12 = exactly all logical Z products.
* 5,632 independent random affine CSS support phase checks on the kernel generators. This is an exact characterization of this fixed code's diagonal single-wire transversal phases. It does not exclude other code families, code switching, multiqubit gadgets or protected resource injection.

## 2. Streamed R14 encoded-resource alternative

R14 removed the invisible exposed P8 fault by using a verified encoded 15-wire resource, two repeated logical joint parity measurements, resource/data detecting cover, Hamming-decoded destructive X readout and physical logical Pauli feedback. R15 exploits the *diagonal domain* rather than repeating everything for every phase.

- Data Z-only errors commute throughout all later diagonal phases, Z parity projectors and Pauli Z feedback. A single such error therefore remains one-site output residual; no need to measure its X syndrome during each phase.
- Resource Z-only errors commute with joint Z projection and are corrected in destructive physical X readout, using the existing 15-wire Hamming decoder. Resource X/Y before projection can flip both repeated parity observations, so retained **two resource-Z stabilizer detection masks cover all15 wires**. Any single resource X component is caught. X/Y after the last joint measurement is also safe under one-site destructive readout.
- Data X/Y errors may alter intermediate measured parity and logical correction branches, but physical X syndrome persists through later logical diagonals: diagonal operations and joint logical Z projectors commute with all data Z stabilizers, and all Pauli frame feedback is Z. Two final data-Z detection masks cover all64 wires. If a data X component arose in any earlier one-fault location, this final clean detection pass rejects rather than delivering a wrong phase. If the sole fault occurs in the final cover itself, prior logical phase actions are exact and the verified cat spread bound leaves at most weight1 output residual.
- R14 pre-verification hitting-set proof unchanged (166 harmful prepared-state cosets, 6 checks). Prepare several independent resource blocks and their disjoint verified-cat prechecks in parallel; the shared data wires idle once per tick rather than once per resource. Transversal resource phases simultaneous. Then sequentially inject/readout/discard each resource; passive resource idles counted through preceding injections. Physical Z feedback combined modulo2 and reserved once at end. Second corrective injection for each odd negative teleportation branch is still required; no 50% success shortcut. Worst fixed slot schedule contains all52 optional corrections, so all78 first terms plus52 correction slots. A skipped branch may skip its resource or reserve its padded idle slot; cost bound is the full slot path, not an expectation.

An accepted one-location fault in a verified measurement is equivalent to at most one-site Pauli modulo measured projector, as independently certified in R14 and rechecked for actual selected local gates. No projection outcome is inferred from a hidden terminal oracle. Observed flags, mismatching repeated joint parity, resource Z syndrome, final data Z syndrome cause explicit abort. A pre-existing arbitrary input error is not part of this clean-input at-most-one total fault contract.

| Parallel prep group size | Worst full-layer locations | Worst ticks | CX/CZ | Peak total wires | Reduction vs R14 projection |
|--:|--:|--:|--:|--:|--:|
|1|1,622,450|19,269|29,894|139|35.89%|
|2|1,253,250|12,769|29,894|139|50.48%|
|4|1,140,610|9,569|29,894|164|54.93%|
|8|1,216,770|7,969|29,894|264|51.92%|

R14 worst full-layer projection: 2,530,716 locations,125,280 CX/CZ, peak174. k4 reduces CX/CZ 76.14%, lowers peak10 wires, and cuts locations by54.93%. This is exact location census composition for the actual phase terms and max correction slots, not a dense 164-wire statevector or multi-fault circuit census. The k4 path enumerates 3,749,622 single-location Pauli branches across declared circuits; zero accepted wrong logical/spread branches. Branches at locations with 3,15 or one possible Pauli/readout faults have unequal weights; do not infer rates directly from raw counts. An additional independent 270 actual forward physical stream samples span three logical representative weights and passive-resource counts0/1/3, stratified 45 each gate/idle/prep/readout category. All expected: 89 accepted exact/contained,181 explicitly rejected, including 28 deferred-data-X and 7 passive-resource-X detections. No hardware or deterministic correction claim.

## 3. Compact terminal detector for the direct local diagonal alternative

The separate R15 direct compiler expands actual logical parity phases into merged physical degree≤3 diagonal monomials, decomposes them into real Clifford/P8 gadgets acting on at most3 data wires and schedules disjoint whole gadgets. Its one-fault argument is stronger than exposed R13 parity pivots: after the faulted local gadget completes, each Pauli component of the fault operator has support ≤3; later ideal diagonal gadgets preserve each X mask. All nonzero X support masks weight≤3 have nonzero syndrome under Z checks; any pure Z component remains local (commutes later diagonal gates) and has nonzero X syndrome. Traceless local Pauli fault conjugation has no identity component. Thus clean terminal extraction projects every gate-layer nonidentity fault out, rather than silently accepting a logical phase. This argument relies on completing disjoint local gadgets before overlapping subsequent gadgets, not interleaving arbitrary CX prefixes. The direct compiler source and independent local unitary oracle are separate deliverables.

No need to read all 52 original syndrome checks just to detect ≤3 support. Greedy GF(2) exact set cover over all 43,744 nonzero masks weight1..3 chooses actual stabilizer linear combinations, with constrained exact parity-completion near finish. Finite five proposals per axis scored on actual local cat resource cost. Result: 12 X and13 Z checks, all 43,744 nonzero low-weight supports detected in each axis, exact original rowspan witnesses. This is detection only, not a decoder for arbitrary errors. The full-basis and sequential candidate controls are retained.

Same-axis checks batched into disjoint verified GHZ prep blocks (all flags verified before any data coupling) and staggered cat-data interactions. Each cat member touches one data site only; extra active-wire idles in actual global schedule are all counted. Global backward fault response includes all cat flag bits and actual syndrome parity flips; independent literal forward simulator checks it. Extraction-only fault (preceding gate layer clean) can reject or leave at most one-site residual modulo measured stabilizer. Gate-origin ≤3 errors with extraction clean are all detected. One extraction fault cannot coincide with one gate fault within at-most-one total fault contract.

| Detector | Checks | Physical locations | Ticks | CX/CZ | Peak total wires |
|---|---:|---:|---:|---:|---:|
| Full original basis, sequential compact cats |52|48,402| see receipt | see receipt | see receipt |
| Selected masks, sequential compact cats |25|26,861|318|1,969|113|
| Full basis, matched group4 |52|21,807| see receipt | see receipt | see receipt |
| Selected masks, group4 ascending |25|14,514|105|1,969|254|

Selected batched detector 33.44% fewer locations vs same group4 full basis,45.97% fewer vs selected sequential. Peak trades space for lower idle exposure. Other group sizes1/2/6/8/12/16 preserved; max256-wire cap selects group4. Actual 65,176 single-location branches: 11,912 accepted contained, 30,490 rejected syndrome,22,774 rejected flag, zero accepted uncontained. Exact global schedule signatures compared with 840 independent literal forward samples. Independently sent 192 gate-origin errors (96 X,96 Z, weight≤3) through full clean physical detector: all rejected. A further 168 full-stream extraction fault samples: 141 rejected,27 accepted contained.

### Combined direct phase+detector modeled bounds

Separate direct compiler's 164,861 phase locations/2813 ticks and 676,635 elementary fault branches plus this 14,514/105/65,176 detector yields 179,375 locations,2918 ticks,17,140 CX/CZ,741,811 branches. At p uniform independent per location, accepting bad output requires ≥2 faults; padded path union bound choose(N,2)p², conditional divide by acceptance lower (1-p)^N. No phase fault accepted as wrong under one-total-fault projection; terminal-only fault is rejected or residual weight≤1. This is a conservative conditional accepted-error bound; no full two-fault recovery or threshold.

R13 conservative decoder had 6,074 weighted accepted-silent wrong branches /15 =404.9333 equivalent failing locations (wrong-Pauli plus non-Pauli; excludes abstentions). Its lower bound on unconditional silent accepted wrong is 404.9333 p (1-p)^(115,534−1) using its padded observed extraction horizon; conditional silent failure is at least this lower. At p=1e-8, direct R15 conditional wrong upper1.611649e-6 vs prior lower4.044658e-6 (**60.15% lower**); at p=1e-9 96.03% lower, p=1e-7 bounds overlap. This compares silent accepted failure, not unconditional application success.

The new postselection rejects all one-event phase faults plus detector rejection coefficient11,479.6, total first-order reject coefficient176,340.6. At p=1e-8, nominal first-order abort ~0.0017634 and acceptance lower0.998208. The prior R13 failure-or-abort benchmark is not directly improved by this; postselection sacrifices throughput and vastly increases CNOT/physical opportunities vs exposed R13. Direct R15 is nevertheless ~14.1× fewer locations than R14 worst encoded-injection projection, and6.36× fewer than streamed encoded R15; physical device feasibility, real error model and arbitrary input-error tolerance remain open.

## Reproduce

Python 3 + NumPy for exact integer and uint64 operations; frozen actual input CSS masks, logical representatives and local verified-cat generator present. R14 source copied only as dependency.

```
python transversal.py
python streamed.py
python detector.py
python batch_detector.py
python independent_stream.py
python -m unittest -v test_r15.py
```

Receipts and manifest identify all tests and source. No remote repository changes.
