# R3 exact quantum puncture geometry: tighter ideal endpoint target

Selected distinct geometry: B127 t6 followed by B2047 t30 with two-coordinate quantum puncturing (both checks shortened). This passes the tighter joint target 1e−13 at 10M requested logical capacity under fixed 13 independent data-fault windows plus terminal readout flip at p=1/1000, ideal preparation/control/reset and separate destructive X/Z readouts. It is not active coherent correction or circuit-level noisy extraction.

| Metric | Selected candidate |
|---|---:|
| Inner CSS | [[127,43,dX,dZ≥13]] |
| Outer punctured CSS | [[2045,1389,dX,dZ≥59]] |
| Tiles | 168 |
| Logical capacity including padding |10,034,136|
| Data |43,632,120|
| One ancilla per independent check |33,597,984|
| Total modeled footprint |**77,230,104**|
| Exact upward-rounded joint upper |**7.349925405523112e−14**|

Compared to 88,489,917 previous footprint this is 12.73% smaller, with the requested new tighter error limit. Additional independent candidates from other tracks may be stronger.

## Actual bounded geometry search

Enumerate 62 odd subgroup lengths up to4095 with GF(2^m) extension m3..18, 326 dual-containing BCH base codes including 212 nonprimitive. For each n, cyclic root exponent set S is a union of binary cyclotomic cosets, and S∩(−S)=∅ ensures dual-containing parity-check geometry. Generate exact independent puncture variants for even puncture count2,4,6 below parent distance. At these counts any removed columns independent (otherwise a parent codeword of prohibited low weight). Search all described monotone improving sequences up to five layers subject to footprint and data caps, with at least one nonprimitive or punctured code. Sound ratio lower bound prunes impossible footprint; nondecreasing probability branches excluded as a declared scope restriction. Actual 25,666 sequence nodes, 24,455 distinct geometry, 80 admissible. This is not exhaustive arbitrary CSS or nonmonotone sequence search. No fictional agents/pattern executions.

## Exact puncturing theorem and matrix proof

For self-orthogonal binary check row space H of dimension r, C=ker H=H^⊥, let P be a set of s coordinates where s<d(C), so restriction rank rP=s (columns independent). Shorten the check space by requiring h|P=0, then delete P. Its image H' is self-orthogonal, of rank r−s, because every shortened row is zero on removed coordinates. Puncturing original C is injective (no nonzero codeword supported entirely on P) and its image lies in ker H'. Both spaces have dimension n−r: (n−s)−(r−s)=n−r. They are equal. Consequently d(ker H')≥d(C)−s, and dX,dZ of corresponding CSS are at least that. New logical count k'=n−s−2(r−s)=k+s. This is a true geometry/code change, not simply scaling an old primitive code.

The selected inner B127 t6 has actual check rank42, k43. Outer parent B2047 t30 has check rank330, k1387. Remove coordinates 0,1 by exact row shortening, check rank328, new n2045,k1389. Full binary row matrices and paired logical representatives are materialized. Each exact primitive cycle traverses all nonzero field elements, and the actual odd root rows span full binary parity checks; even roots are Frobenius powers. For a nonzero binary kernel word with w≤2t distinct locations, the first w consecutive BCH roots yield an invertible Vandermonde system (nonzero distinct location fields), contradiction. This proves classical lower distances13 and61 respectively, hence punctured lower59. The full concatenation lower product is767 per axis, not distance-round promise. Actual distance may be greater; no exact minimum claimed.

Concatenation uses 2045 disjoint inner blocks, outer code on each of43 corresponding logical lanes. Inner and outer paired logical generators prove lifted stabilizer orthogonality and independent rank. Any nontrivial logical on one axis must occupy at least outer lower distance inner blocks, each nontrivial inner logical support at least inner lower distance; product lower bound. If at most t_outer inner blocks have any incorrect logical lane per axis, every outer lane corrects, regardless of correlation among lanes of the same block. Across child blocks, independent physical error bits and local decoding imply independent bad-block events. First scalar bad-block upper q1 is tail(127,6,p_eff), outer scalar upper q2 tail(2045,29,q1), where p_eff=(1−(998/1000)^14)/2. Exact integer binomial tails rounded upward at scale10^100: q1≈.002034984199130746, q2≈2.187477799262831e−16. The rigorous union is 2×168×q2, covering all padded tiles; it does not multiply by 10M logical lanes because q2 bounds any-lane failure in a whole tile. No assumption of independence between axes or outer lanes.

## Actual decoder proof and extraction tradeoff

For the destructive punctured endpoint, a measured punctured word is padded with each of four possible erased bit values. Run actual parent BCH syndrome Berlekamp-Massey/Chien decoder radius30 on each; accept only a corrected punctured codeword within29 of observed word and satisfying shortened checks. When true error≤29 one fill equals the original erased codeword bits and parent decoding succeeds. Uniqueness follows d'≥59 (two distinct codewords cannot both be within29). This avoids any assumption that hidden erased bits were known.

Actual local decoder replay:56 inner nonzero codeword tests,29 outer nonzero codeword/erasure-fill tests (including max radius),43 actual outer lane decodes with correlated max bad-child subsets. This is actual classical endpoint decoding, not full-width native quantum shots. The complete matrix artifact is source-bound to the frozen R1 field/rank helpers. Independent audit separately verifies puncture and recurrence.

Conservative one ancilla per independent stabilizer counted. Exact ideal extraction gate accounting:153,792,518,208 CNOTs/round, maximum check55,488. Bounded stabilizer quotient gauge descent on inner logical reps preserves logical labels and pairing, reduces to137,142,777,408 CNOTs, maximum check43,520 (116,616 actual gauge trials). Still impractically high-weight for physical noisy extraction; no flag/cat ancilla, gate fault or hardware depth claim. The destructive endpoint protocol itself does not need active repeated extraction; conservative ancilla footprint retained.

All per-axis binary error masks 2^43,632,120 are covered mathematically by the bound; actual executed cases separately stated. No full-size matrix or synthetic shot counts.

## Reproduce

    python codes.py
    python search.py
    PYTHONDONTWRITEBYTECODE=1 python matrices.py
    python refine.py
    PYTHONDONTWRITEBYTECODE=1 python decoder.py
    PYTHONDONTWRITEBYTECODE=1 python accounting.py
    python receipt.py

Requires frozen sibling R1 field/rank helpers already source-bound. Matrix artifact is compact check/logical masks, not a fully expanded concatenated matrix.
