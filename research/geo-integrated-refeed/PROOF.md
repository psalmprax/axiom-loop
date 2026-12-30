# Guarded linear geometry extension — exact two-branch chart
This is a new bounded complement to GEO R2, not a claim that the original R2 code supports conditional charts. At most one immutable classical condition c is permitted per contiguous window; nested outer guards are unchanged. Only X-basis permutation gates CX and SWAP (ordinary or direct condition) enter the window. No quantum/classical write to the guard bit, measurement, phase, or guard-stack change is crossed. The source physical coordinates and every other operation are preserved.

Let A be the linear map when c=0, B when c=1. Each is invertible over GF(2). For an inactive enclosing scope both are identity. For active scope choose an exact linear synthesis of A. Then synthesize the conditional residual B A^-1 after A, or A^-1 B before A. Both realize the pair (A,B) exactly. We compare the source and both alternatives, retaining only strictly fewer literal gates and non-increasing CX-equivalent cost (SWAP=3 CX) separately in each branch. The candidate generator tries Gaussian and Patel–Markov–Hayes block synthesis, reverse and transposed orientations; original unconditional sublist retained when cheaper. Windows capped at512 gates and 48 touched wires. This is a declared bounded search family, not a global minimum proof.

The independent checker consumes source literal gates and new plans, separately evaluates 900-wire GF(2) basis rows for both c values; it refuses changed guard/scope, nonlinear or phase gates, aliases, overlaps and branch cost increases. No phase term inside a CX/SWAP window, so the complete signed map is exact. The KMB splicer verifies actual source opcodes, condition operand ordinals, register bytes, complete output column readback and unchanged opaque sections. Width and all nonlinear/measurement events are unchanged.

First literal integrated refeed: 48,025 controlled windows considered, 150 accepted, 6,548 fewer instructions and the same savings in CX-equivalent cost in both branches. All 270,000 900-wire basis checks passed. Source R2-first candidate rebase independently produced the same reductions; the 16 further literal instructions removed by second pass verified with 3,600 900-wire basis checks. Third pass, 47,959 windows considered, zero admitted. These are exact local reductions, not a proof of universal synthesis optimality.

## Reproduction
From workspace parent, with C++17 and Python/NumPy:
    g++ -O3 -std=c++17 geo-refeed-r13/guard-geometry/propose.cpp -o /tmp/geo-guard-propose
    g++ -O3 -std=c++17 geo-refeed-r13/guard-geometry/check.cpp -o /tmp/geo-guard-check
    /tmp/geo-guard-propose SOURCE.kmb PLAN.tsv > proposal.json
    /tmp/geo-guard-check SOURCE.kmb PLAN.tsv > proof.json
    python geo-refeed-r13/guard-geometry/splice.py SOURCE.kmb PLAN.tsv NEW.kmb splice.json
Refeed the admitted output; stop if plan contains zero windows. Independent complete native testing uses the same original Kickmix archive and matched panel as prior Integrated R39+.
