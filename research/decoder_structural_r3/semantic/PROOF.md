# Narrow decoder R3 classical/HMR semantic optimization

## Native result

All three actual complete 889Q streams were improved without changing a quantum gate, guard push/pop, HMR event, or T-like count. No 887Q complete binary was present: six 887Q local-head forward/inverse components were inspected separately, not misrepresented as a complete decoder.

| Complete donor | Source instructions | Final instructions | Deleted | Static T-like unchanged | Stream reaction depth unchanged |
|---|---:|---:|---:|---:|---:|
| Cost52 R6 | 49,659,995 | 48,981,371 | 678,624 | 334,716 | 39,539 |
| Cost58 R6 | 49,659,761 | 48,981,137 | 678,624 | 334,710 | 39,595 |
| Combined gauge+rank | 70,681,248 | 70,001,334 | 679,914 | 334,686 | 39,595 |

Every final variant was tested with two actual official-sampler batches (4,096 shots per donor and candidate, archived and fresh seeds) and two fully dirty all-register batches (512 per donor and candidate). All quantum outputs, all classical outputs (including temporary bits), phase vectors, and active-T totals matched exactly. Official-sampler panels had zero value, exclusive phase, raw phase and mask errors. Fully dirty panels require paired equality, not official legal-word correctness.

| Complete donor | Official active instruction total before | After | Savings |
|---|---:|---:|---:|
| Cost52 | 157,041,729,433 | 156,074,199,198 | 967,530,235 (0.6161%) |
| Cost58 | 157,042,147,908 | 156,074,599,126 | 967,548,782 (0.6161%) |
| Combined | 203,198,672,490 | 202,231,091,870 | 967,580,620 (0.4762%) |

Static instruction savings are 1.3665% for both Cost52/58 and 0.9619% for Combined. The actual competition score depends on width, sampled active T and error count, all unchanged here. **This is a certified active-instruction reduction, not a competition-score improvement or a wall-clock speed claim.**

Final raw pins:
- Cost52: `90e50a7272a5a369b9490acd80c6683e2aad6fb6d4c51d143c7d2ee82455d9de`
- Cost58: `c5c4969d3610d063eed987b6694b6e874688b1bf0c333fd0ce65fb99985c4097`
- Combined: `db008a11bbd45fa0862bee03e765192188cf0def40e92d69582aff4a7a754f20`

Raw source pins and all kept column reads are bound by the respective build JSON.

## Proof of exact transformations

**Classical toggles.** A classical XOR toggle on target b with activation g is b ← b⊕g. Two such toggles cancel if their entire guard stack is identical, the literal condition bit is unchanged, and no intervening operation reads or writes b. Direct self-control is excluded. The initial scanner identified 924 such disjoint pairs per complete source, and an independent reverse decoder verified actual source endpoint opcodes, bit identities, guard push instance, next read/write, and last condition-bit writes.

**Dead stores.** Classical writes to b are unobservable if b is never read by any retained conditional operation or guard push before a later unguarded overwrite of b. HMR always remains in the stream because it has quantum phase/reset effects, but its unguarded classical overwrite is an admissible terminator. All bits are considered live at program exit, including scratch and input-mask registers. Initial forward discovery identified 36,027 dead stores per Cost52/58 and 36,477 Combined; the reverse independent checker confirmed each actual terminator and all intervening reads. These plus the nonoverlapping pairs removed 37,875 / 38,325 instructions.

**Recursive fixed-point DCE.** Discarding an unread conditional classical store also discards its condition read, which may expose another dead store. A single reverse liveness pass computes this recursion on the reduced stream. Live state starts true for every output bit. For each retained quantum/classical op or guard push, its condition bit becomes live. An unconditional retained overwrite of b makes its preceding value dead. A classical store whose target is dead is discarded and its condition does not become live. This removed 640,749 additional writes per Cost52/58, and 641,589 Combined. An independent forward checker (not the same reverse recurrence) tracked every pending changed value in the reduced stream; any retained read of a pending bit fails, all pending changes must end at actual retained unconditional overwrites, and none may survive program exit. This proves equality for arbitrary dirty classical/quantum inputs and every HMR outcome, not merely sampled legal inputs.

The two certified deletion sets were composed by exact rank/select coordinate mapping back to donor instruction indices, with inverse rank check and disjointness. The builder removes only classical setter/toggle opcodes, checks all unchanged quantum operands and HMR/guard stream bytes, keeps register definitions, and compares all retained columns after writing.

**Fixed point.** On each final binary, the reverse recursive pass found zero further dead stores; literal guard XOR cancellation found zero further pairs. A stronger canonical guard pass compared conjunctions of immutable (bit, write-version) snapshots across different push instances, deduplicating repeated predicates, and also found zero further pairs. This is a fixed point of these specific safe transformations, not an unrestricted global optimum.

Two forged first-stage certificate endpoints were rejected independently with exit134 and no removal file. A separate local native identity panel exercised seven actual rewrite rules (direct and guarded HMR sink; phase compensation; current classical control; XOR control polarity for CCX/CCZ; CSWAP). All 57,344 paired dirty signed lanes agreed; every 14/14 omitted/flipped-polarity mutant run was detected, covering 172,032 actual native executions including mutants.

## Nonlinear semantic search and honest limits

A separate complete stream abstract interpreter symbolically tracks Boolean expressions over opaque independent atoms from arbitrary dirty Q/B input, guard snapshots, classical stores, HMR reset, and fresh measured bits. It retains bounded exact XOR/AND algebra, including associative monomials, complement and guard-restricted product identities. Forgetting due expression bounds introduces a distinct fresh atom: it cannot authorize a false equality. It checks zero/one control, equal/complement, current classical literal or polarity, control XOR relationship, product implication and CSWAP equality under control. On all 334,710 Cost58 and 334,716 Cost52 T-like instructions no strict exact nonlinear replacement was found. Six 887Q local head forward/inverse binaries (their actual source hashes listed) likewise produced zero admitted reductions, not a complete 887Q test.

Direct HMR sinking with diagonal phase compensation found zero candidate pairs on both narrow donors. Four independent 64-lane dirty heuristic scans of full Cost58 gave 13,977 apparent zeros/equalities. Actual literal inspection exposed rare 24-bit zero-test conjunctions rather than a proof that a control is identically zero. For example, 11,307,133 is the eighth prefix of a 24-bit conjunction, and the two flags at 37,709,041 are distinct conjunctions; local arbitrary input can make one true and the other false. None of these heuristic candidates was promoted. No gate was removed because it happened to be inactive in sampled lanes.

The exact scope is conditional classical DCE and XOR cancellation. Quantum semantics, resource width, static/active T and observed errors are retained. The final candidates remain research variants unless their parent donor is independently admitted on the complete official score panel.
