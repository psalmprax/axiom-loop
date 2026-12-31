# AXIOM-NEXUS-QOS R1: actual GTC arithmetic adapter

Campaign `dea7b8386f11fca637b6f82559c279273157a7432e8396e21fb9b89d354c68c8`.
Actual AXIOM-GTC pinned detached commit
`eed94a2069f0011530ac3030bf68c30ec777ab29` at
`qos-nexus/repos/axiom-gtc`. Read-only clean checkout. Each receipt records
file SHA-256 checked against the exact Git object. The adapter imports and
executes upstream GTC rather than copying or pretending a similar algorithm
is GTC.

## Exact transfer

The frozen R4 arithmetic template implements an invertible Boolean map
`(c,x,y) -> (c,x,y XOR c A x)` for each disjoint original matrix block.
The source is the actual R4 selected V3 circuit (R3 journal ancestry and
R4 receipt) on 100,000 fully used wires. No additional wires or measurements.

1. Pinned upstream GTC
   `axiom_ir_linear_network.pack_nonlinear` moves only commuting linear gates
   across CCX, `commute_cancel` removes identical commuting involutions,
   `resynthesize` searches exact bounded CNOT matrix paths, and
   `blocked_linear_chart_r30.linear_chart_candidates` synthesizes exact
   relative affine charts. Applied to actual disjoint linear support regions
   of each frozen circuit block, comparing each proposal to its incumbent.
   The rank of M-I provides a CNOT lower-bound skip; matrix signatures cache
   already exact local synthesis. Max two recursive rounds per block.
2. Derived dual chart: run the existing frozen R2 exact rank/transvection
   recipe on `A^T`, then reverse and transpose gates to return to A.
   For fixed c, a CX or CCX is a binary transvection, so matrix product
   transposition reverses gate order and exchanges target and nonshared
   control. The common control is unchanged. Every dual candidate is
   independently exact ANF verified for arbitrary dirty values. Apply
   pinned GTC affine resynthesis to improved dual candidates. This is
   a new adapter proposal using existing R2 and GTC code, not an upstream
   GTC invention claim.
3. Select exactly one strict gate-count winner per mutually exclusive
   original block from R4/GTC/dual-GTC. CCX count equals the original rank
   lower bound. Independently certify the entire candidate via R4 union
   support ANF (changed regions), literal equality for unchanged regions,
   and run a separate original matrix row oracle versus literal gate
   interpreters on 192 dirty-basis trajectories per arm per template.
   Full native 10M offset replay and APEDP independent verifier owned by
   neighboring tracks.

## Measured fixed-map counts

| Template | Frozen R4 gates | Pinned GTC alone | Dual+GTC alone | Selected | Saved | CCX unchanged |
|---|---:|---:|---:|---:|---:|---:|
| 100K primary | 412,066 | 410,514 | 407,808 | 406,269 | 5,797 | 10,786 |
| 100K heldout | 475,532 | 473,564 | 471,746 | 469,790 | 5,742 | 12,142 |
| 10M mixed repeat (50 each; arithmetic count) | 44,379,900 | 44,203,900 | 43,977,700 | 43,802,950 | 576,950 | 1,146,400 |

The 10M row is algebraic composition of 100 disjoint validated instances,
not an independent native performance result; neighboring track executes
the full 10M actual literal offset replay. Exact fixed-map CCX minimum is
unchanged (measurement-free Boolean X/CX/SWAP/CCX model). No general quantum
minimality, statevector, hardware or speed claim.

Selected block counts: primary 107 GTC, 298 dual-GTC, 766 unchanged R4;
heldout 96 GTC, 309 dual-GTC, 754 unchanged R4. Each template had exactly
405 changed regions independently proved, and every source/candidate gate
owned once. Direct oracle checked 19.2 million output bits per arm/template
(192×100,000), all exact. Search statistics marked "proposed" describe
attempts, not accepted global gate reductions; actual savings above from
final literal counts.

Canonical pinned outputs:
- primary `cae96af35b13e0ebbe77f1012dbef1d5943437273900c6cb1a654508b90756d2`
- heldout `d0a9c2ee386b52c390befa1a88bafd40a23f80fec36376804ce841b358027643`

## Reproduction

```sh
qos100k/venv/bin/python -m pytest -q qos-nexus/gtc/test_gtc_refeed.py
qos100k/venv/bin/python qos-nexus/gtc/gtc_refeed.py primary
qos100k/venv/bin/python qos-nexus/gtc/gtc_refeed.py heldout
qos100k/venv/bin/python qos-nexus/gtc/dual_chart.py primary
qos100k/venv/bin/python qos-nexus/gtc/dual_chart.py heldout
qos100k/venv/bin/python qos-nexus/gtc/merge_charts.py primary
qos100k/venv/bin/python qos-nexus/gtc/merge_charts.py heldout
```

Two regression groups pass: 40 random dependent CX/CCX circuits with full
independent ANF + direct bitplane, 80 random rectangular matrices with
exact transposed rank certificate + actual pinned GTC refeed. Candidate
and exact verification receipts are in `output` and `dual`. No source repo
changes or pushes.
