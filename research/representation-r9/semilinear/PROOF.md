# R9 semilinear execution chart: fused-output exact bit tables

R8 verified Phi(v)=A sigma(v), including the twisted composition law. For finite fields GF(2^d), every Frobenius twist is GF2-linear; every field multiplication by a fixed coefficient is also GF2-linear. Therefore the map over n words induces a binary linear operator L on nd bits. Its images on the standard binary basis uniquely determine it. A packed-column table T_j(z)=sum_{b set in z} L(e_{j,b}) (XOR) yields L(x)=XOR_j T_j(x_j) when each chunk covers disjoint bits. Because each T_j is a full packed output word vector, the method fuses output rows; word-aligned half-word chunks avoid first packing input and avoid n^2 field lookup operations. The exact implemented n*d≤48 fits one uint64. Padded unused bits are never read from valid domain values. This is a linear representation of the semilinear field map, not a general absolute-shtuka action or quantum hardware gate synthesis.

Independent oracle in R8 checks irreducibility, polynomial long division and literal iterates of the original map. R9 power is binary exponentiation in the twisted composition law. All 144 actual R8 matrices, fresh powers, 18,432 fresh vector checks (two chunk plans on 64 vectors each), 5,400 basis columns, 89,088 table entries, 288 corrupted tables refused. Independent literal iterates on three vectors each also confirm the powered maps. Candidate packs/unpacks all input/output arrays at runtime; no hidden conversion. Shared log-table/field initialization recorded separately, common matrix-power cost charged in NumPy and final native holdout.

## Comparative measures
Initial NumPy packed chunks beat faster of vectorized field-log and field-LUT baselines in all 24 benchmark cases, median 1.69–2.00× single-batch total incl common exponentiation (initial common field construction separate). However initial generic native packed-bit plans lost against native direct field LUT in most cases; retain negative results. Added specialized fixed n/d native direct field LUT comparator, plus fused-output word-aligned and unrolled chunk variants. Earlier warm-only packed LUT gains do not imply native speed. Native original and intermediate source versions saved for reproduction.

Final development policy: first R8 case of each (d,n) pair chooses cheapest setup+10 batches among specialized field LUT, full word packed and smaller word chunks. Memory objective restricts plan bytes to <=25% full field LUT. Second case per pair reported during development, then freeze policy receipt (SHA in heldout). Fresh 36 disjoint matrices (three per dimension pair, indices mod12 in 3,7,10), new powers/4096-word-vector inputs. All 331,776 native vector comparisons exact, 9,384 independently verified word-table entries; all arithmetic input/output conversion included in native readout call, FFI overhead included, one-time table setup charged plus 10 batches and shared powered-matrix setup. Precomputed field logs/twists shared; no claim of cold process latency.

| Frozen route | Total wins/ties/losses | Median setup+10 batch ratio | Median warm ratio | Median plan bytes/reference |
|---|---:|---:|---:|---:|
| Latency |33/3/0|1.1414×|1.3191×|1.0|
| Memory cap |9/0/3|1.2417×|1.1456×|0.05208|
| GF4096 latency (9)|9/0/0|1.3735×|1.1439×|0.04167|
| GF4096 memory (9)|9/0/0|1.3717×|1.1561×|0.04167|

The GF4096 selected fused half-word chart uses 16–32× fewer lookup bytes, median 24×, and improved both full setup-amortized latency and warm latency on this panel. At GF64 memory cap, all three cases lose full time despite warm improvement; no universal speed/memory claim. Small fields can use larger full-word tables (up to 2×) for speed. Plan bytes are not process RSS or hardware energy. Native C++ O3 -march=native on this computer; no external library superiority asserted.

## Replay
Requires actual R8 folder (frobenius certificates and independent checker) relative to this R9 directory. Python NumPy; C++ compiler. Run benchmark.py; compile native_kernels_original.cpp into native_kernels.so then native_compare.py; compile native_kernels_word.cpp then word_compare.py; compile native_kernels.cpp then word_compare_unrolled.py and heldout.py. The frozen heldout uses the original word-unrolled-receipt.json choices, so replay heldout without re-timing the developmental policy if testing the original locked choices.
