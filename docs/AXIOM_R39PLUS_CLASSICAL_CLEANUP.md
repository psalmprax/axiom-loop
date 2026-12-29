# R39+ complete-source classical liveness cleanup

**Scope:** frozen R39 complete 900-qubit KMB, raw SHA-256 `85580d99b0d71753e4a07f346e532c00eee9e886ff7943755fc2df0b12872af7`. The corrected deletion patch (original event indices) is integrated by the separate combined-candidate emitter. This work does not reduce width, change a quantum/HMR operation, or certify an official score.

## Soundness correction

An earlier experimental mask incorrectly interpreted opcode 0 as a no-op. Official Kickmix identified it as global signed phase `NEG`. Its deletion is invalid even though it has zero quantum operands. The initial combined candidate failed official simulator-core phase tests. That mask is **rejected and superseded**, not a result. The corrected screen retains all 65 unconditional NEG instructions even when inside a guard scope, restores 48 corresponding guard scopes, and treats all retained NEG as quantum phase operations. The independent small signed simulator now applies `NEG` as phase multiplication by -1, and its tamper test rejects deleting one.

Official opcode map was confirmed by converting a text circuit through the pinned `kickmix.so` (SHA `c66b3216c4029e0cdfd09054306aa0feadf53ab2f50c1164e37f752874e5005e`) to KMB. This yields NEG=0, POP=1, Z=16, X=17, CZ=32, CX=33, SWAP=34, CCZ=48, CCX=49, BIT_STORE0=64, BIT_STORE1=65, BIT_INVERT=66, HMR=80, PUSH_CONDITION=129, and direct condition variants Z=144, X=145, CZ=160, CX=161, BIT_INVERT=194. This covers every actual R39 opcode.

## Two separate full-source proofs

1. `axiom_r39plus_dead_classical.cpp` proposes removals by backward classical liveness. Classical register output bits start live. Dead BIT_STORE0, BIT_STORE1 or BIT_INVERT may be removed; a retained unconditional assignment kills prior liveness within the current branch; direct conditional assignments do not. At scope boundaries, branch-local kills are conservatively restored because the branch might not execute. Only a balanced scope containing no retained instruction may be removed. HMR, all quantum gates and NEG are always retained.
2. `axiom_r39plus_dead_verify.cpp` independently checks the exact proposed mask by forward difference-taint. Initially every source/candidate bit is equal. A deleted classical assignment may taint its target. A retained unconditional rewrite or HMR can erase the taint on that branch. Scope entry snapshots record taint changes; branch exit joins with the original input taint. Every retained direct guard and PUSH guard must read an untainted bit. Every deleted scope must be symmetric and contain only deleted events. The checker refuses deleting any quantum operation, HMR or NEG, requires full KMB operand-column consumption and rejects tainted registered outputs. Therefore all retained quantum/HMR events execute under identical conditions and identical event identity, and final registered classical values agree. This is branchwise exact up to the shared random outcomes at the unchanged HMR events, not a statistical acceptance test.

| Full source statistic | Value |
|---|---:|
| Dead classical writes removed | 23,802 |
| Empty balanced scopes removed | 320 |
| Total events removed | 24,442 |
| Retained guard read checks | 60,421,197 |
| Unchanged quantum and NEG operations | 49,533,110 |
| Unchanged HMR records | 90,213 |
| Classical events checked | 55,236,791 |
| Taint clears | 7,313 |
| Width | 900 → 900 |
| Static T-like count | 317,271 → 317,271 |
| Instruction count if applied alone | 168,219,242 → 168,194,800 |

The deleted events consist of 15,448 `BIT_STORE0`, 542 `BIT_STORE1`, 24 `BIT_INVERT`, 7,788 conditional `BIT_INVERT`, and 320 each of PUSH/POP. No quantum operand columns, HMR records, registers or other immutable sections need changes. The emitter must update total instruction count, classical operand count and direct guard operand count. The candidate manifest stores expected header counts and hashes; reaction depth and official simulator-core outcome of the combined binary belong to the subsequent combined verification.

## Reproduction and tests

Compile both native scripts with `g++ -O3 -std=c++17`. Execute `axiom_r39plus_dead_classical R39.kmb mask.bin`, then `axiom_r39plus_dead_verify R39.kmb mask.bin patch.tsv`. The mask is one 0/1 byte per source instruction and has SHA `8f9abdf3927f3898123024e7d56ba9531b4649e753e3a757b0d55be37d2e34fd`. The exact tab-separated event list comprises original source index, opcode, classical operand or -1, direct condition or -1. Its uncompressed SHA `f285e10ec93eacd61070364fe84107ddc374d214ae877a8feef418331bc47dbd` is archived under `runs/axiom_r39plus/classical-deletions.tsv.gz`.

`PYTHONPATH=tests python tests/test_axiom_r39plus_dead_classical.py` passed two tests. These perform signed branchwise comparisons over 12 independently generated nested-guard programs, all 64 quantum basis inputs and all 4 classical input assignments and both measurement outcomes (6,144 exhaustive branches), and reject five adversarial deletion masks including live assignments, HMR, NEG, a retained conditional quantum event in a deleted scope and asymmetric PUSH/POP deletion. The test reference applies the officially confirmed NEG sign. A more expensive BDD Boolean simplification experiment was interrupted without a verified mask and contributes no changes. Width remains 900; this is a modest exact cleanup rather than a breakthrough on the 889 target.
