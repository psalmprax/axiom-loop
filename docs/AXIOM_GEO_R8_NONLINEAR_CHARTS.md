# AXIOM-GEO R8 — nonlinear truth-space chart discovery

**Decision:** admit the new 19-AND GF(64) inverse as a research chart, not
as the complete-decoder benchmark. Keep R39+ and the compact 20-AND inverse
as the respective complete-decoder and width-sensitive local incumbents.

## Geometry

A reversible arithmetic function can be represented as a sequence of nested
Boolean-function spaces over GF(2). For six input bits, represent every
function by its exact 64-bit truth vector; multiplication of functions is
bitwise AND. Let (S_0) contain the constant and six input coordinates,
(T) the six inverse-output functions, and (V) the 27-dimensional span
of the actual 20-AND source network from R51/R52. Search codimension-one
subspaces (H = \ker h \subset V) with (S_0+T \subset H).

For every chart, the relaxed fixed point is formed by adjoining the
intersection of the span of pair products with H. It is an upper
relaxation; its failure would exclude the entire chart, but it does not
give an AND-count certificate. In this experiment all 16,383 first-stage
charts survived the relaxed test.

The actual closure is stricter: for each available affine left factor a,
solve the exact kernel of the map (b \mapsto (a \cdot b) \bmod H).
Admit only **one actual AND of two available affine functions** for each
new independent direction. Late left-factor search is bounded; exact
stalls are distinguished from budgeted stalls. Source-gate preference is
an alternative policy, not a restriction to the old order.

The successful chart with (h=32768) has dimension 26 and is generated
from the constant/input span by 19 actual products. Two alternative
successful charts use h=1835008 and h=14680064. All independently verified
as subspaces of the source truth space, containing every target; all 64
scalar inverses are correct using a separate carryless polynomial division
reference. This is a new exact representation within this project; it is
not an assertion that the mathematical concept is new to science.

## Resource results

The new joint lowering retains two carried control-parity accumulators,
uses triangular affine rebasing (including the forward/reverse cost of
each affine shift), and emits output terms immediately; dead leaf products
are reclaimed once all descendants are cleaned. The same search budget
is applied to both the source and challenger charts. All costs below
are literal executable local circuits, not extrapolated decoder counts.

| Local oracle / lowering | Qubits | HMR-cleaned CCX | Fully unitary CCX | CX | HMR reaction depth | Local Q²T (HMR) |
|---|---:|---:|---:|---:|---:|---:|
| Original 20-AND, naive | 34 | 20 | 40 | 866 | 4 | 23,120 |
| 20-AND, joint width-first | **26** | 20 | 40 | **294** | **7** | **13,520** |
| First 19-AND chart, joint | 32 | **19** | **38** | 380 | 14 | 19,456 |
| Alternative chart, joint | 33 | **19** | **38** | 388 | 12 | 20,691 |
| Preferred-source 19-AND chart, joint | 32 | **19** | **38** | 329 | 8 | 19,456 |

The naive source depth is lower because it retains all products; the
compact schedule trades some reaction depth for fewer live products. X
and CX are separately counted in the native receipts. The preferred
19-AND chart improves non-Clifford count by 5% but is 43.91% worse on the
local Q²T proxy versus the equally optimized 26-qubit reference. We also
found an improved compact 20-AND local representation: 34 to 26 qubits
and 866 to 294 CX versus the naive *same-source* backend. This is not a
claim against the original production compiler's allocator.

We recursively re-fed **all three selected 19-product charts**. Each
has 8,191 output-preserving codimension-one candidate charts, all were
screened by actual closure with a 16,384 left-factor cap. No 18-product
network was admitted. Their 81,090,060 combined probes are in the raw
receipts; some late stalls are capped and the three supports differ.
Including the exploratory searches, 102,668,740 left probes were made
(overlapping runs included). This is a finite search frontier, not a
global lower bound or a proof that 19 is minimal.

## Independent verification

- All four selected joint charts (20-product reference and three
  19-product alternatives), both cleanup models, were emitted as KMB,
  read back and checked with original Kickmix, SHA-256
  c66b3216c4029e0cdfd09054306aa0feadf53ab2f50c1164e37f752874e5005e.
- Each of the eight selected binaries ran all 4,096 Cartesian input/dirty
  output assignments, four times: 131,072 native shots, zero value,
  restoration or phase errors. HMR coefficients are also symbolically
  checked for every input and every branch bit separately.
- Independent scalar and literal circuit tests, including malformed
  chart and mutated-output controls. The 2-to-1 product control confirms
  the search can actually eliminate redundancy.
- The previous exact tests and all focused tests are recorded in tests.log.
- The source 20-AND incumbent's full width, narrow width, and three
  challenged geometries are differentiated. The full decoder was not
  modified or rerun, and no global score claim is made.

## Reproduce

From repository root, with the original authorized Kickmix module on
PYTHONPATH (compatible Python 3.13), recreate fresh output directories:

```sh
export PYTHONPATH=.:scripts/research:"$OFFICIAL/kickmix"
E=docs/evidence/axiom-geo-r8
S=docs/evidence/axiom-fleet-r7/inverse-source.txt
g++ -O3 -std=c++17 scripts/native/axiom_geo_hyperplane_closure.cpp -o /tmp/geo_hyperplane
/tmp/geo_hyperplane "$S" /tmp/hyperplanes.json 65536 512
/tmp/geo_hyperplane "$S" /tmp/hyperplanes-portfolio-wide.json 65536 512 portfolio
/tmp/geo_hyperplane "$S" /tmp/hyperplanes-prefer.json 65536 512 prefer
mkdir -p /tmp/r8-joint
python scripts/research/axiom_geo_joint_review.py "$S" "$E" /tmp/r8-joint
python tests/test_axiom_geo_hyperplane.py
python tests/test_axiom_geo.py
python tests/test_axiom_geo_convergence.py
```

All original receipts, KMX/KMBs, and full re-feed logs are in
`raw-evidence.zip`. Selected binaries and requisite test receipts are
also committed directly. No stage merge or hosted CI assertion.

**Next mathematical obstacle:** the 19-AND charts discover a genuinely
smaller nonlinear function span but use denser dependency chains.
The next representation search must constrain *live quotient rank* and
nonlinear depth during discovery, rather than optimizing multiplicative
complexity first. This is not a need to abandon established mathematics.
