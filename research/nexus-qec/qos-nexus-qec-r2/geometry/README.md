# R2 mixed geometry: tighter ideal endpoint target

Requested joint probability ≤1e−8 over 10M logical bits, fixed 13 independent data-noise windows and terminal flip at p=1/1000, ideal preparation/control/reset and separate destructive X/Z readouts. This is not active fault-tolerant logical memory or physical gate noise.

## Actual searches and distinct scope

The initial factorial-moment union search and refined significant exact-binomial/rigorous decreasing-tail-ratio search enumerate ordered code sequences bounded by explicit maximum block data and number of levels. The final refined mixed search covers 365,692 actual sequence nodes, 331,871 mixed Hamming/BCH or GTC-inclusive sequences, 92,107 strict GTC-inclusive; 91,424 mixed target-feasible, 29,273 strict. The best whole-block Hamming/BCH family requires392,967,155 total data+ancillas at joint≤7.826533e−12; strict GTC-inclusive best629,377,120 total at joint≤2.834075e−11. Neither beats the 367,244,874 incumbent footprint. Hamming is mathematically equivalent to a t=1 primitive binary BCH code, so these construction categories are distinguished honestly; only GTC-inclusive is clearly distinct from symmetric BCH workstream.

The bounded weak-axis-matched asymmetric strict-GTC search covers8,102 actual nodes,8,056 GTC-inclusive, no target-footprint admissions. Sound rate lower bound 10M*(2n/k−1) prunes descendants exceeding footprint; saturated probability upper and block caps used conservatively. No universal asymmetric optimization claim.

## New dependent lane transfer

Independently audited first-level native n31-t2 lane certificate from the R2 lane specialist supplies exact per-lane first-level upper bounds; this geometry search does not repeat the histogram or claim its work. Subsequent inner-block lanes are independent across disjoint physical child blocks, although within-block lanes can correlate arbitrarily. For any one outer lane, its bad-child count is dominated by Binomial(n,q) for q equal worst first logical lane error per axis. The threshold t corrects all error subsets of weight≤t. Subsequent per-lane upper bounds therefore compose by monotone tails, and union over ALL padded logical lanes and both separate basis readouts. This is not the earlier whole-block union; use each formula with its own scope.

Actual 90,228 dependent outer-search nodes (82,046 mixed,1,690 strict GTC), five mixed admissions, no strict GTC admissions. Strongest mixed candidate:

- n31-t2 → n63-t3 → n127-t4 → H8 [[255,239,3]]
- Two blocks, 63,247,905 physical data and 5,039,793 logical capacity each.
- 126,495,810 data +116,416,224 one ancilla/check = **242,912,034 total** (all padding included).
- Full padded capacity10,079,586; joint upper **6.193334790659827e−9**, passes tighter target.
- CSS distance product lower bounds945 each axis, not equal distance-round horizon claim.

This mixed Hamming/BCH family reduces prior footprint by about33.85%, but does not displace any stronger independently verified pure-BCH extended candidate. Its Hamming layer is not claimed to be a mathematically non-BCH family. Strict GTC/non-BCH search did not beat the footprint.

## Exact matrix/source proof and extraction tradeoff

Selected matrices from frozen n31-t2, n63-t3, n127-t4 prior native distance certificates and R1 gauged H8. Their GF2 ranks, Hx-Hz commute, logical pair and check/logical orthogonality are rechecked. For actual explicit n31×n63 selected prefix (1953 physical/297 logical), checked685,584 commute,88,209 paired logical and491,832 check-logical identities. Actual first-layer native correction table rebuilt and matched all497 rows. Executed128 BCH/Hamming two-level correlated child-error cases, including all 11 logical lanes simultaneously co-failing in the one outer Hamming-correctable bad child, 1,408 outer lane decodes passed.

Exact stabilizer gauge shortening changes only representatives, not logical labels, with independent rank/equivalence checks. Full selected hybrid extraction accounting (not hardware or fault-tolerant schedule): one ideal ancilla per independent check, 599,884,929,096→341,807,318,056 ideal CNOTs per full extraction round, maximum check weight3,265,920→1,126,400. Very high weight/extraction cost remains a serious practical limitation. Endpoint protocol does not require active extraction; conservative ancilla accounting retained. No flags/connectivity/link overhead or noisy gate guarantees.

No full millions-qubit shots or literal full-level matrix materialization claimed. Source/target identities and exact analytical proof are in the receipts, with actual search counts and separate reuse of previously measured native certificates. All binary error patterns are covered mathematically by the tail bound (2^126,495,810 per basis for selected physical data), not literally enumerated, nor fictional agents.

## Reproduce

From this directory with sibling R1 geometry/rate-bound and R2 lane artifacts:

    python search.py
    python asymmetric.py
    python lane_transfer.py
    PYTHONDONTWRITEBYTECODE=1 python certify.py
    python receipt.py
