# FLUX — a calculus of parity exposure

This experimental language treats a circuit as an ideal binary linear map together with the record of which input parities a particular fault can disturb. It uses standard linear algebra, Pauli propagation and Walsh analysis. No priority claim is made. Related starting points include [Amy, Azimzadeh and Mosca](https://arxiv.org/abs/1712.01859) on parity networks and [Flammia](https://arxiv.org/abs/2108.05803) on Pauli channel eigenvalues.

## Grammar and semantics

Write the wire count, a vertical bar, then space-separated control>target gates in execution order. Wire zero is the least significant bit. The empty sequence is the identity. The parser accepts any directed CX, while optimize restricts synthesis to a bidirectional three-wire path. There are no ancillas or free permutations.

Each CX is followed by an independent ZZ on that gate's two wires with identical probability p strictly between 0 and 1/2. There are no other errors in the base model. The two output bits are a and a XOR b. Their parity is b. Thus the ZZ sign is precisely the parity on the target just before the gate. Store that input parity mask once, even if it appeared before.

A term is a pair (A,H) with ideal matrix A and multiset H of nonzero parity masks. Applying (A,H) then (B,K) gives

$$
(BA,\ H \uplus A^T K).
$$

Each mask in K is pulled back separately. Associativity follows from the transpose product law and distributivity over multiset union. For a nonzero input difference d, define

$$
E_H(d)=\sum_{m\in H}[m\cdot d=1].
$$

The dot product is binary. Addition outside the brackets is ordinary integer addition. For the input matrix unit indexed by x and y, each sign-sensitive gate contributes a factor r = 1−2p after averaging. The output is the matrix unit indexed by Ax and Ay multiplied by r raised to E(x XOR y), taking E(0)=0. Thus the representation predicts this channel for arbitrary density matrices. It does not generally predict other noise channels.

## Inverse and bound

For nonzero m the multiplicity is

$$
h_m=-2^{1-n}\sum_d E_H(d)(-1)^{m\cdot d}.
$$

Expand each bracket as half of one minus a Walsh character and use orthogonality. Consequently, the entire exposure vector determines the multiset. It need not determine gate order. In this model, channel equality implies equal ideal maps by testing diagonal inputs, then equal exposure by testing off-diagonal matrix units, then equal multisets. The converse follows by construction. The inverse routine checks multiplicities, not circuit realizability.

Each nonzero parity is one on exactly half the input differences. For k gates,

$$
\sum_{d\ne0} E_H(d)=k2^{n-1},\qquad
\max_{d\ne0} E_H(d)\ge\left\lceil k2^{n-1}/(2^n-1)\right\rceil .
$$

This rules out long paths without assuming that adding a gate always hurts the worst case.

## Example and finite certificate

Both programs output (a XOR b, a XOR b XOR c, a XOR c).

    3 | 1>0 0>1 1>2 0>1 2>1
    3 | 1>2 0>1 1>2 0>1 1>0 2>1

For differences 1 through 7 their exposures are (2,2,4,1,3,3,5) and (2,4,4,2,4,4,4). The shortest paths require five gates and all peak at five. The six-gate witness peaks at four. The bound rules out anything below four at six gates or more. This is global optimality for the stated graph, gate set and objective.

Two checks agree on every achievable peak per length and map through nine gates. One merges equal signatures. The other directly evolves all seven differences for every one of 349,525 ordered paths including the empty path. Every one of the 168 maps has a peak at most six by length nine. Ten or more gates have peak at least six. Six maps strictly improve over their best shortest program. On four fully connected wires 10,065 of 20,160 maps have different peaks among shortest programs. The four-wire check only searches shortest programs.

## Trade-off and reproducibility

For equal superpositions of distinct words with arbitrary relative phase the worst fidelity is (1+r^W)/2 for peak W. At p=0.01 the five- and six-gate examples give 95.1960% and 96.1184%. Their uniform pair means are 97.2105% and 96.6617%. With an independent per-gate erasure e into an orthogonal flag, multiply fidelity by (1−e)^k. The six-gate witness wins strictly for e below (r^4−r^5)/(1+r^4), about 0.9596% at this p. This erasure extension is analytical.

Run python check_flux.py for the integer checks. With qiskit 2.6.3 and qiskit-aer 0.18.4 run python flux_aer.py for 28 pairs times two programs times three noise settings. These are numerical checks of a hypothetical model. They do not measure a device.
