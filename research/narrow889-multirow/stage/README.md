# Stage integration, 30 December 2026

This update supersedes the original resource-reporting limitation in the [frozen report](../README.md). The original archive manifest describes the source archive, including files outside this checkout. Only public project inputs and evidence belong here. The competition kit and compiled KMB are separate.

## Complete circuit

The [unchanged official CLI](official-cli.json) finished all 102,400 shots, depth calculation and scoring locally. The previous run hit a virtual memory ceiling during reporting. This run used sufficient address space, one worker, bounded allocator arenas, 2,048-shot batches and the matched explicit seed 301230114500. It returned PASS with **one value error**, zero phase errors, depth 39,540, 889 qubits, 55,505,510 instructions and 334,768 static Toffoli-like gates. No hosted submission was made.

The 889Q mean is 334,239.06251 active Toffoli-like operations. Cost is 316,123,985,549.8853 against 305,730,597,483.9385 for the [900Q matched reference](../replay/geo-301230114500-receipt.json). Lower wins. At unchanged errors, mean operations must drop below 323,250.095 to win, a reduction of 10,989 in whole operations. Keep GEO as the cost reference.

* The [two input plans](../rank42/) were restored from the archive and matched their original hashes. The 42-product rewrite already occurs in 2,718 calls. It saves 1,867,266 CX and zero CCX. The arithmetic replay passed 32,768 signed lanes and rejected all 399 omitted-gate controls. No savings from an unintegrated 24-bit field kernel count here.
* [Two-batch regression](failure-replay.json) reproduced the archived 412 wrong syndrome bits on batch 34 lane 392. Batch 44 lane 1873 passed on this circuit. The independent 426-case stress panel passed, but does not cover the failing word. The failure test deliberately checks for the exact existing defect on a frozen hash. A corrected circuit needs a separate acceptance run.
* [Pair scan](screen.json) pulled the second CCX through the intervening CX network by conjugation. Of 277,925 such pairs, 156 had nonlinear dependencies and 277,769 failed the shared quadratic form or common-factor test. No fusion candidate survived. This is a local screen over the complete instruction stream. It cannot rule out larger rewrites.

## Component results

[Packed control](controller.json) uses 21 workspace wires including two retained bits. Prefix 34 falls from 187,665 to 84,357 Toffoli-like gates and from 235,657 to 98,789 instructions. The signed native replay checks every word for prefixes 0 through 10, then samples boundary and random words through 34, totalling 26,623 lanes. The first hit of threshold T in the unit walk i − 2Fᵢ requires i ≥ T and equal parity. Testing just those indices needs at most ceil(k/2) hit counts. With T = C_high + 2ʲ, the test uses Fᵢ + floor(T/2) ≤ floor(i/2). The offset sum fits six bits. For zero high part it is at most 50. Otherwise reaching C_high needs at least C_high forward steps, and the offset is at most C_high. Reverse replay clears temporary state.

Two retained bits still put the conditional arithmetic schedule at 840 + 20 + 25 + 2 = 887, excluding extra control and routing. Neither a complete 887Q nor 885Q decoder was produced. No control savings have been credited to the full 889Q circuit.

## Compiler and discovery checks

[Benchmarks](benchmarks.json) report 26 small cases with per-case lexicographic selection by T, CX, gates and depth. The portfolio includes external routes. Its 774 gates and 262 CX compare with 872 and 324 for PyZX, both at 122 T. The internal route alone used 933 gates. The external versions were Qiskit 2.6.3, pytket 2.18.6 and PyZX 0.10.9. Only selected circuits undergo the additional independent replay in the summary script.

The 1,800 ms process CPU target per seed included training and search. Charging recorded final proof replay too gives 5.498 s for adaptive versus 5.687 s for the strongest fixed policy across three seeds. All 360 outputs were rechecked. Adaptive used 20,819 combined CCX and CCZ versus 21,999. This bounded comparison includes timing overruns. It establishes neither general recursive improvement nor independent blind validation. The separate rule transfer test verifies all eight inputs of a carry and an active-low sensor voter, rejects output mutations and reduces the ANF baseline from three ANDs to one in each case. No policy defaults changed. Accelerator and physical-device results remain open.

## Reproduction

Run from this directory with the original kit and uncompressed binary. The official replay requires the matching Python 3.13 native extension. Use enough address space for depth reporting. The script refuses mismatched hashes.

```sh
python3.13 replay.py "$KIT" "$KMB"
python3.13 replay.py "$KIT" "$KMB" --failures
PYTHONPATH="$KIT/kickmix" python3.13 controller.py
python3.13 screen.py "$KMB"
```

With the four pinned companion checkouts, their Python import paths, and optional compiler dependencies available, run from the LOOP root.

```sh
python scripts/research/omega_qdc4_panels.py portfolio /tmp/portfolio.json
python scripts/research/omega_qdc4_rsi.py /tmp/rsi.json --budget-ms 1800
python research/narrow889-multirow/stage/benchmarks.py /tmp/portfolio.json /tmp/rsi.json
```
