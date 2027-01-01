# NEXUS-QOS higher-rate CSS geometry: exact bounded data-memory candidates

## Scope and two distinct noise contracts

This is a new code family search, not a physical quantum computer or arbitrary fault-tolerant logical gate implementation. The strongest footprint candidate uses ideal syndrome extraction/reset and independent binary data faults p=1/1000 per axis. The second candidate uses a fixed 13-round separate-basis destructive memory horizon with 13 independent data-fault rounds at p=1/1000 plus one independent final data readout flip at p=1/1000; noisy intermediate syndrome reports are ignored, ideal gates/reset assumed. It is not the incumbent's distance-round MWPM decoder contract (the new code distance is different), and must not replace the incumbent merely from these results. No noisy gate or high-weight check flag/cat extraction is established.

## Exact family and proof

A dual-containing Hamming CSS base Hm has n=2^m−1 data coordinates, Hx=Hz=H with all nonzero m-bit columns. The m rows are independent, every row weight 2^(m−1) and pair intersection 2^(m−2) even for m≥3, so commute. k=n−2m. There are no zero or duplicate columns, hence no nontrivial logical word of weight 1 or 2. Columns 1,2,3 sum to zero and their triple is not a stabilizer (all nonzero stabilizer rows have weight 2^(m−1)>3). Thus dX=dZ=3. Actual GTC geometry helpers generate/check explicit Hamming matrices. The real pinned GTC parity_k16_css64 code has [[64,16,dX≥9,dZ=7]], verified by its exact half-four syndrome collision certificate: 679,121 actual weight≤4 patterns per axis, no X-sector nontrivial collision, Z witness weight7. The actual probe compared nine pinned GTC candidate families (including BB72), 2,095,210 weight-bounded syndrome records. All actual base check and logical pairs are materialized in matrices.json.

For inner [[n0,k0]] and outer [[n1,k1]], use n1 disjoint inner blocks. For each of k0 logical lanes, apply outer checks on that lane across all n1 blocks; lift the outer logical operators in the same manner. The X/Z stabilizer count per axis becomes n1*r_inner + k0*r_outer. Cross-inner logical pairs equal identity, so lifted X/Z check commutation follows from outer code commute; pairing and independence follow in the inner logical quotient, and n=n0*n1,k=k0*k1. Any nontrivial undetectable logical Pauli must affect at least d_outer inner blocks on some lane, with each nontrivial inner logical requiring at least d_inner physical support. Thus per-axis distance lower bounds multiply. Explicit small H3×H5 and H3×GTC matrices and their complete checks are in matrices.json; the multi-million-wire blocks are exact recursive artifacts, not expanded.

The decoder guarantee addresses correlations between lanes: define an inner block bad if it has *any* incorrect logical bit on the given axis, or decoder failure. Lower blocks use disjoint physical fault bits and local decoding, so bad-block events are independent across those blocks. If at most t_outer=floor((d_outer−1)/2) blocks are bad, **every** outer logical lane suffers at most t_outer bad coordinates; all lanes recover, even if failures in one block are arbitrarily correlated. This inductively bounds probability of any logical axis error in one entire superblock, not a per-lane independent approximation. No cross-block or cross-axis independence is needed for final union bound.

For an upper q on bad-block probability, upper next-layer probability is ≤ C(n,t+1) q^(t+1) (union over all subsets of t+1 failed blocks); first small layer uses exact binomial tail. Search performs integer ceiling at 10^−60 units. The full logical width is union bounded over blocks and both axes. Analytical pattern family is all per-axis binary masks (2^N for N physical data), with exact lower guaranteed good-pattern recurrence G_i = Σ_{j≤t_i} C(n_i,j)(2^Nprev−Gprev)^j Gprev^(n_i−j). This is mathematical coverage, not literal executions or agent count.

For the 13-round endpoint variant, intermediate stabilizer extraction uses ideal nondemolition measurements; readout faults flip only classical reported bits, which are ignored. In each basis, accumulated relevant physical Pauli components are independent XORs of 13 independent p faults and the final data measurement flip: q=(1−(1−2p)^14)/2. Ideal data measurement of a logical basis codeword yields its logical label after CSS syndrome correction (syndrome from measured bits); stabilizer translates do not change logical label. Intermediate states after Pauli errors remain stabilizer eigenstates, so ideal extraction does not spread data errors. This is a fixed destructive endpoint guarantee only, not nondestructive coherent recovery with noisy extraction or d'=distance rounds.

## Selected candidates and extraction accounting

| Contract | Base order (inner→outer) | Data | One ancilla/check | Total | Joint upper |
|---|---|---:|---:|---:|---:|
| One ideal data interval | H5,H5,H6,H7 |30,755,844|20,589,912|51,345,756|0.00002137762543 |
| 13-round destructive endpoint | H3,GTC-k16,H5,H8 |442,680,000|432,642,000|875,322,000|0.000305262579 |

Both use 10M requested logical capacity with rounded block count (four 7,688,961-data/2,541,483-logical blocks; 125 3,541,440-data/80,304-logical blocks). The ideal-only per-axis distance lower is81; endpoint variant X≥243, Z≥189. Separate model results are not directly comparable against incumbent 337 physical/logical as promotion claims. 13 perfect-syndrome cycles of the first code separately have union bound ≤0.000277909131, still scoped ideal.

Each independent stabilizer is counted with one full-round ancilla (no flag/cat additions). This is a sufficiency accounting for ideal sequential parity-star extraction, not a minimum or actual fault-tolerant hardware schedule. Exact lifted stabilizer weights are recursively calculated: W_axis(new)=n_outer*W_axis(inner)+W_axis(outer)*sum(weight(inner logical axis reps)); sum lifted logical weights multiplies. These can be large despite low qubit count.

A second exact stabilizer gauge search shortens logical representatives without changing logical labels. All Hamming cosets exhaustively searched; GTC uses bounded pair descent. Pairing, commutation and original quotient identity independently checked. Actual representative trials 176,624. This reduces ideal candidate per-full-round CNOTs from226,926,883,584 to7,003,081,728, max check446,400→16,128; endpoint variant46,326,174,750→19,233,672,750, max126,720→32,256. Still high-weight and not circuit-noise fault tolerance.

A shallower ideal-data-only Pareto alternative uses GTC-k16 then H8: 75,382,656 total data+ancillas, 1,654,395,024 ideal full-round CNOTs, maximum check weight1,792, union ≤0.000031076914. It trades a modest footprint increase for much lower extraction cost. All its explicit base matrices are in the same artifact.

## Executed verification

Actual finite sequence search enumerated 5,981 admissible ordered layer sequences (up to six layers; per-block data cap10M) under each contract; 4,421/950 feasible respectively; 56,515 outgoing cap edges refused. The search uses the 11 Hamming sizes m=3..13 and actual GTC-k16 geometry; dominated GTC variants are probed, not repeated in mixed enumeration. This is a restricted global search, not all CSS codes.

Actual syndrome decoder replay tests original and shortened gauge separately: 8,210 base correctable error cases each (7,234 GTC, 6,210 comparisons using actual GTC decoder), 1,490 ideal syndrome parity extraction replays /871,458 literal classical CNOT updates, 600 two-layer correlated child failure cases /7,600 outer lane decodes, six deliberate nonzero logical error controls. This is exact classical error processing and ideal extraction truth testing, not full quantum shots, not literal millions-qubit stabilizer circuits.

Reproduce with pinned sibling GTC checkout and Python:

    python probe.py
    python matrices.py
    python search.py
    python gauge.py
    python accounting.py
    python replay.py
    python receipt.py

Only compact recursive matrix artifacts and receipts are required; do not generate enormous full-level matrices or claim hardware deployment from these bounds.
