# R2 BCH fallback: 10M endpoint memory upper ≤1e-8

Campaign `8c9546f7308bdc546fab8f64d4ff56db38243609dcc6e88772b368eb54f54756`.
R1 sealed parent receipt `60087e7d47d051f2bd434d2d884393835df4adaa951499c2bc8287e22cd41967`
unchanged. This track uses exactly the seven previously independently
certified CSS BCH matrices and native syndrome tables. No new code families
or upstream GTC algorithm attribution.

The matched model is 13 rounds of independent physical X and Z faults
p=1/1000, terminal basis readout flip p=1/1000; intermediate syndrome
readouts are ignored/marginalized. Ideal preparation, gates and reset.
Separate destructive X and Z endpoint memory only, not active repeated
correction or arbitrary live-state quantum storage/control. Effective
terminal per-basis physical bit probability exactly
`(1-(998/1000)^14)/2`. For each recursive code level, corresponding
logical input coordinate errors from distinct inner blocks are independent;
different output logical lanes may be correlated. Exact monotone binomial
tail and union bound over all target/padded lanes, both bases.

## Exhaustive ordered search

All 137,256 ordered sequences of lengths1..6 (seven code choices, repeats
allowed) evaluated, no random candidate filtering. 39,186 unique exact
tail evaluations and98,070 cache reuses. Exact integer complement binomial
tail formula, upward fixed-point round at scale10^40. 31,326 target-admitted
and 31,106 both target/padded-capacity-admitted profiles. Six physical vs
target-bound nondominated points; naive syndrome-extraction cost and max
check weight also recorded for each feasible portfolio point. Selected
minimum physical footprint among certified **homogeneous whole-tile**
profiles within this bounded search. Not a claim of global arbitrary-code,
heterogeneous-packing or exact decoder optimality. Final selected recurrence
recomputed at scale10^80; direct positive binomial tail sum exactly equals
complement recurrence at every level.

Selected sequence [[31,11,5]]→[[63,27,7]]→[[127,71,9]]→[[127,71,9]],
aggregate n=31,499,937/k=1,497,177, seven tiles, logical capacity10,480,239,
unused480,239. Data220,499,559 + modeled stabilizer ancilla210,019,320 =
**430,518,879 modeled physical qubits** (87.225% below prior d13 physical
footprint, +63,274,005 vs R1 BCH endpoint). Exact target joint upper:

`0.0000000081564951317252101168697144218297074589936357253970514170758767686`

Full padded capacity joint upper:

`0.00000000854820183828166843500125390025221514703360018810994687462438696694756954`

Both pass the user target1e-8. R1 bound reduced by factor2332.85. Product
distance lower bound2835, not a claim of optimal decoding or exact
aggregate distance.

Naive full direct syndrome extraction would require38,635,262,393,364 CX
over13 rounds, max check weight1,632,960; far greater than surface d13.
These reads are ignored by the selected endpoint decoder, and they may be
omitted in this ideal endpoint model, but every independent stabilizer
ancilla is conservatively counted. Preparation, layout, routing, arbitrary
logical gates and circuit faults not priced.

## Actual full logical-target replay

Reuse actual frozen R1 native table reader/decoder by including its source;
only profile list and controlling loop changed. Two fresh runs separately
X/Z actually sampled220,499,559 independent effective physical data bits
per basis and decoded all10,480,239 capacity including target10,000,000.
Raw error counts3,048,737 /3,052,553; zero observed target/unused errors.
Local native endpoint wall times1.313 s/1.446 s (not quantum hardware or
full noisy circuit simulation). Effective probability sampling quantized
floor(p*2^64) within2^-64 of exact p; rigorous proof uses exact rational.
Adverse one tile at p_eff=.05 produced748,376/1,497,177 logical errors.
The zero observations do not constitute the small error guarantee; the
exact upper is the proof.

## Reproduction

Prior R1 matrix files and native tables must be available unchanged
and hash-matched to the parent receipt. Regenerate tables using the R1
source if not bundled. From workspace root:

```sh
python qos-nexus-qec-r2/bch/search.py
g++ -O3 -std=c++17 qos-nexus-qec-r2/bch/replay.cpp -o qos-nexus-qec-r2/bch/replay
R1=qos-nexus-qec/rate-bound/output
R2=qos-nexus-qec-r2/bch
"$R2/replay" "$R1" '31:2,63:3,127:4,127:4' x 7 254923820937480855 2027010211 10000000 >"$R2/output/replay-x.json"
"$R2/replay" "$R1" '31:2,63:3,127:4,127:4' z 7 254923820937480855 2027010212 10000000 >"$R2/output/replay-z.json"
"$R2/replay" "$R1" '31:2,63:3,127:4,127:4' x 1 922337203685477580 2027010213 1497177 >"$R2/output/replay-adverse-x.json"
python "$R2/finalize.py"
```

The sealed receipt SHA binds exact search, source and native sample
timing receipts; rerunning timing naturally produces a new evidence
hash. Regression tests verify the original sealed receipt, so use a new
directory/version for subsequent runs if preserving custody.
