# R15 direct low-locality diagonal logical phase compiler

## Actual input and result

The input is the frozen 64-data/12-logical CSS code and the 78-phase synthetic logical layer used by R12–R14. Each target has a physical logical-Z representative. Codeword bits are affine linear functions of 20 X-stabilizer coordinates and 12 logical-X coordinates. The existing R14 encoded resource injector is a separate architecture.

For a physical parity mask Q, the binary XOR has the exact mod-eight polynomial
    XOR(Q) = sum x_i - 2 sum x_i*x_j + 4 sum x_i*x_j*x_k (mod 8).
Every higher term is divisible by 8. Therefore sum over all actual logical targets with their phase exponents gives a single diagonal polynomial. Merge identical monomials modulo 8 before compiling. This delivers the same total phase on all computational bit strings for the chosen representatives, and the same logical layer for all stabilizer support words.

The local basis is single-wire P8 powers, even-coefficient controlled-phase (CS, CZ, CSdg), and CCZ. A controlled-S uses 2 CX + 3 P8; CCZ uses the exact six-CX live parity walk and seven P8 gates. Each gadget returns the computational basis bit string unchanged, so disjoint local gadgets can be greedily scheduled as batches. Each elementary circuit and idle location is paid. There are no additional ancillas in the phase layer.

A separate coordinate optimization selects physically equivalent Z masks (same X syndrome zero and same logical-X parity) jointly across the 78 targets. It includes the independent minimum masks, the original chart, consistent XOR chart, exact near-weight candidates and up to 256 distinct minimum masks per target from the existing native MITM method. The native search considered 679,121 radius-4 and 8,303,633 radius-5 patterns. Independent minimum masks alone are not globally cost-minimal; correlated larger representatives sometimes cancel more cubic terms. The final 517-candidate finite portfolio gives an independently verified reduction, not a global optimum.

| phase layer | 10-CX independently minimum-mask starting version | selected 6-CX joint representative version |
|---|---:|---:|
| Singleton/pair/triple terms | 55/1167/2921 | 32/412/2412 |
| T/P8 primitive phase operations | 22,827 | 17,777 |
| CX | 30,760 | 15,046 |
| CZ | 392 | 125 |
| Ticks | 4,439 | 2,813 |
| Gate and data-idle locations | 252,944 | 164,861 |
| Gate-layer elementary Pauli branches | 1,132,656 | 676,635 |
| Extra phase ancillas | 0 | 0 |

The final gate count is paid and independent of postselection. Optimization used cost based on exact local decompositions; the final actual schedule is independently counted.

## Exact verification

- All 43,745 weight-0-through-3 inputs check the exact squarefree degree≤3 phase polynomial. Since the higher-degree terms vanish mod8, this checks every coefficient and proves equality with the source parity sum on all 2^64 computational bit strings for the chosen representatives.
- 21,008 local gadget truth and phase checks; all 4,096 logical labels and 128 affine stabilizer-supported labels exactly agree with intended logical phase.
- All 43,744 nonzero supports of weight≤3 have nonzero syndrome in *both* relevant CSS check arrays.
- Independent local dense-unitary fault replay across all 11 distinct elementary gadget types, 273 local fault branches, max identity coefficient 5.58e-17 and max Pauli reconstruction error 1.16e-16. This validates the local circuit decomposition numerically; the support and trace argument below is exact and not a numerical error-rate estimate.

## Single-total-fault postselected support proof

A fault inside a one-, two-, or three-data-wire diagonal gadget, including active-wire idle, is a traceless Pauli error conjugated by the remaining local elementary gates. At the end of that gadget it is a linear combination of nonidentity Pauli operators, each confined to ≤3 wires. Faults on other idle wires remain single-site. A subsequent ideal diagonal operation can change/spread Z components of an X/Y error but **cannot change the X bit-flip mask**. For any nonzero X mask of weight≤3, the Z check syndrome is nonzero, regardless of the accompanying Z polynomial. If X mask is zero, the component is pure Z, remains local through later diagonal gates and has a nonzero X check syndrome unless identity. The trace condition excludes identity. Hence every gate-layer single fault aborts on a clean terminal measurement of a detector covering all these supports. The proof covers all modeled elementary Pauli branches by local structure, not an enumerated global 64-qubit density-matrix simulation. No one-fault accepted wrong logical operation.

If the sole fault is in the actual verified-cat terminal extraction, the input to extraction is a clean encoded output. Use the independent R15 detector certification to establish its return/abort and residual error contract. A detector fault and a phase-layer fault together are two total faults, outside this proof. No retries or unconditional correction are claimed. Report conditional accepted-error bounds separately from failure-to-produce-output (abort). R13's much cheaper exposed phase route is not comparable on accepted-output error alone.

This is a specific proof-producing postselected logical gate architecture, not deterministic full fault tolerance, a hardware measurement, or an arbitrary quantum computation threshold. Refer to r15-qec for compact observed detector and streamed encoded-injection alternative. No GitHub writes.

## Run

From parent directory with frozen AXIOM-R14 checkpoint:
  g++ -O3 -std=c++17 r15-diagonal/mitm_candidates.cpp -o r15-diagonal/mitm_candidates
  r15-diagonal/mitm_candidates 4 <r15-diagonal/mitm-input-4.txt >r15-diagonal/mitm-alternatives-4.txt
  r15-diagonal/mitm_candidates 5 <r15-diagonal/mitm-input-5.txt >r15-diagonal/mitm-alternatives-5.txt
  python r15-diagonal/optimize_masks.py
  python r15-diagonal/diagonal_layer.py r15-diagonal/optimized-masks.json
  python r15-independent/local_fault_oracle.py

Saved original intermediate schedules and receipts remain separate; the packaged generator emits the final 6-CX route. The binary included is Linux x86-64.

## Composed full-layer resource contract

Combine the paid phase schedule with the independently certified R15 group-4 verified-cat observed terminal detector. The detector uses 12 X and 13 Z linear-combination checks, covering every nonzero weight≤3 support in both axes; 14,514 locations, 105 ticks, 1,969 CX/CZ, peak 254 wires; all 65,176 single-location detector fault branches classified, zero accepted uncontained. That is a separate exhaustive detector census, not an enumeration of every 64-qubit phase trajectory.

Total direct layer: **179,375 locations, 2,918 ticks, 17,140 CX/CZ, peak 254 wires**, zero accepted wrong logical under the stated one-total-fault clean-input contract. Relative to R14's worst-layer resource projection (2,530,716 locations, 125,280 CX/CZ), this is 92.91% less locations and 86.32% fewer CX/CZ, although the peak terminal detector wire count increases from 174 to 254. Compared to the R15 streamed projected worst layer (1,140,610 locations/164 peak wires), the direct route trades more peak detector wires for lower opportunities and elementary interactions. Resource projections and full exact schedules are distinguished.

With N=179375, common independent location probability p, all >=2 events pessimistically charged as bad, acceptance≥(1-p)^N. Conditional accepted-uncontained upper ≤ choose(N,2)p²/(1-p)^N. At p=10^-10 it is 1.6088e-10 versus R14 prior projection upper 3.2031e-8 (~199.1× smaller conservative upper, not a direct measurement or proof of actual rate ratio). At p=10^-8 it is 1.6117e-6 vs 3.2843e-4. Single gate-layer faults reject; the gate-single-fault abort probability lower bound at p=10^-8 is 0.001646, so this architecture must NOT be advertised as unconditional reliability superior to R13 exposed P8. The no-fault acceptance lower bound is 0.998208 at that rate. Repeated retries, higher-order correction and hardware noise not established.

Replay: `python r15-diagonal/compose_bounds.py` after the selected detector receipt is available. The included native MITM binary rebuilt byte-identically with the disclosed g++ command, no Windows binary.

For the same uniform modeled p=10^-8, the earlier R13 matched decoder's silent-wrong lower bound is (6074/15)*p*(1-p)^(115534-1)=4.044658e-6. Because an unconditional silent-wrong probability is a lower bound on its probability conditional on acceptance, the direct R15 conditional upper1.611649e-6 is 60.15% lower than that old lower under the specified model; this does not establish a lower abort-inclusive failure rate. The detector contributes an abort first-order coefficient11,479.6, in addition to the phase layer164,861, yielding total176,340.6; at p=10^-8 this first-order term is about0.0017634. The fully postselected accepted-output objective remains different from unconditional delivery.
