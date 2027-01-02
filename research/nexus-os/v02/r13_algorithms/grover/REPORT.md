# R13 exact Grover marked/unmarked quotient

Challenger `algorithm.rs`, public `grover_opt(args:&[u32])->Result<([i64;16],usize),u32>`: same R12 input/return schema, mark indexing, explicit iterations, ties, refusal and probability rounding. R12 exact source fetched from GitHub commit200e90e blob `bae949f837bddd6d1ece5046e3d5dbadb677c8be`, SHA `a752d4d0cbf6f82c83820fe9acb1696725f1568b06d495d5f1e1b948dfdd9890`; independently matches restored integration tree. R12 remains intact.

## Exact class reduction

Uniform preparation, Boolean marked phase oracle and global diffuser commute with permutations acting separately on the marked and unmarked sets. Consequently every marked basis amplitude is A, every unmarked amplitude B. With K marks and N states, initial A=B=1 (absent class B=0). The oracle turns A→−A. The sum after oracle is `T=−K A + (N−K) B`. R12's N-scaled diffuser gives the exact two-coordinate recurrence `A'=2T+N A`, `B'=2T−N B`, B=0 if absent. Weighted norm `K A² + (N−K) B²` is checked against N^(2r+1) after every iteration. Per-class probabilities reconstructed as A²/norm and B²/norm, totals exact integer ratios; tie-breaking labels recovered from admitted 64-bit mark membership mask. Arithmetic checked in i128/u128; probability×1e9 nearest rounding uses checked multiplication/division when representable and the same overflow-safe remainder algorithm otherwise. No statevector approximation or output regression. No known-class assumption beyond R12's explicit supplied marked set.

This is a concrete finite permutation-invariant quotient analogous to AXIOM-GTC geometry-aware exact representation reduction, not a claim of a novel mathematical law or broad quantum simulation. Repeated diffuser work N→2 coordinates (1 absent class), weighted norm likewise. At N64 active amplitude storage 1024→32 bytes, explicit amplitude array eliminated; auxiliary scalars, membership and actual stack overhead not included. Mark validation remains O(K). Quantum oracle invocation count (iterations), phase oracle function, conceptual Grover diffuser and gate-level implementation cost unchanged; no reduction in physical quantum queries or general gate count from this fixed-iteration **classical simulator** optimization. Raw speed gain includes exact ppb fast path, not solely amplitude class compression.

## Independent verification and benchmark

Actual shared native library contains baseline and challenger compiled with identical Rust1.85.1 -O3 overflow checks. 7 Rust tests passed baseline+candidate, no_std freestanding target compiled. Independent full exact Fraction statevector + actual R12 receipt matched all 3,473 cases (55,568 fields), including all 1,386 parameter q,K,rounds combinations,512 fresh random mark configurations,1,365 exhaustive small-domain masks/rounds,105 explicit dense NumPy oracle cases and benchmark points.3,247 ties, max analytic sin² discrepancy6.33e−15;16 invalid cases refused by each, sentinel preserved. Max bound and ppb long-divide overflow tested. No source changes outside assigned directory.

Native full route benchmark includes input validation, mark membership, arithmetic, norm checks, probability/classical-query output creation, and output copying. Same ctypes FFI harness and compiler; 2,000 evaluations per arm, 9 alternating pairs per panel. Actual AMD EPYC9V74 CPU,105 fresh shape/mark/iteration timing panels:105/105 observed wins, median5.35×, min2.13×, max13.00×. N64 median at r=0/1/3/6/10:9.08/10.72/12.40/11.58/9.18×. Timing empirical only, no hardware speed guarantee. Exact query counts identical. `receipt.json` records every panel, matched timings, amplitude bytes and diffuser updates.

## Optional query budget (separate experiment)

Offline comparison under *known K*, explicit budget B∈{1,3,6,10}; evaluate independent rational probabilities for each integer t=0…B, choose max exact probability with earliest tie. Replay actual selected t through native challenger. Across 504 (N,K,B) cases,317 success probabilities improved vs always spending whole budget,187 tied,380 use fewer ideal oracle calls. Does not modify fixed-iteration ABI, assumes known marked count (explicit mark set), no claim of discovering K without cost; simulator-side selection work is not included in query count. `budget_reference.py`/`budget.json` preserve evidence separately. In physical black-box search an oracle verification query may be needed and K may be unknown.

Reproduce from directory:
```
rustc --edition=2021 --crate-type cdylib -C opt-level=3 -C overflow-checks=yes -D warnings harness.rs -o libgrover_r13.so
rustc --edition=2021 --target=x86_64-unknown-none --crate-type staticlib -C opt-level=3 -C overflow-checks=yes -C panic=abort -D warnings harness.rs -o grover.a
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python reference.py
python budget_reference.py
```
