# Rank-deficient saturated local-global atlas with archimedean metric

## 1. Constructive integral ambient criterion

Let C=Z^n, 1≤r<n, and V⊂Q^n be an r-dimensional rational subspace. Its
saturation S=V∩C is a primitive rank-r sublattice. Provide an integer
n×r embedding P and an integer r×n left inverse T with

    T P = I_r.

Then P has rank r, V=im_Q(P), and S=P Z^r. Indeed if z∈C∩V, z=P x for
rational x, then x=T z∈Z^r; conversely integer combinations of columns
of P lie in C∩V. The left inverse thus proves saturation without rational
division. Conversely if S is primitive, C/S is torsion-free finitely
generated abelian, hence free; choose a complement and its projection
onto S to obtain an integer left inverse in any basis of S. Equivalently
the gcd of maximal r-minors of P is 1 (Smith normal form). The independent
oracle checks this gcd directly and then uses nonzero row-submatrix
Cramer's rule plus all ambient rows to recover coordinates; it does not
trust T.

Let L⊂Z^r be a full-rank lattice in this saturated coordinate chart,
N≥1 with N Z^r⊂L, and local embedded submodules U_p⊂(Z/p^a)^r for every
p^a||N. Apply the CRT preimage theorem in rank r, not ambient n:

    L = span_Z [ N I_r | e_p G_p ],
    e_p = (N/p^a) ((N/p^a)^(-1) mod p^a) mod N.

Let H be its integer HNF basis, D>0 an explicitly recorded denominator.
The rational embedded lattice is uniquely

    Λ = (1/D) P H Z^r.

For x∈Q^n, let z=D x. Membership holds exactly iff z∈Z^n, P T z=z,
and T z belongs to each specified local module after reduction mod p^a.
The equality P T z=z is equivalent to membership in V, and T z is then
integer; the CRT theorem recovers the remaining finite-index lattice.
This is a constructive necessary and sufficient criterion within the
declared fixed saturated span and valid conductor. Congruences alone
in ambient n do not recover a rank-deficient rational subspace.

If local inverse-image indices are I_p, each I_p is a p-power
(quotient of (Z/p^a)^r), and [S:P L]=∏ I_p=|det H|.
The independent oracle verifies maximal minors of the actual local
generator matrices [p^a I_r|G_p] and literal inclusion of every
reconstructed basis column in every local module, together with the
index identity. Inclusion plus equal index proves equality, not merely
equality of abstract torsion.

## 2. Archimedean metric is an additional datum

Supply a symmetric positive-definite ambient bilinear metric M (the
implementation accepts exact integral M, and exact rational lattice
denominators). The saturated-chart Gram and physical lattice Gram are

    G_S = P^T M P,
    G_Λ = D^(-2) H^T G_S H.

These matrices determine the lengths and angles in the given chart. A
claimed Gram must be exactly the pullback. A non-positive metric or false
claim is refused. The exact squared covolume is

    det G_Λ = det G_S · (∏ I_p)^2 / D^(2r).

Writing I_p=p^{ell_p}, we get the mixed local/archimedean volume identity

    log covol_M(Λ)
      = (1/2) log det(P^T M P) + Σ ell_p log p − r log D.

The implementation verifies squared rational covolume, not approximate
logarithms. This is a geometric lattice-volume identity, not a proof of
an arbitrary height theory on schemes or stacks. The independent
determinant oracle uses actual metric factors F and positive weights w
such that M=F^T diag(w) F, and exact Cauchy-Binet:

    det(B^T M B) = Σ_{|I|=r} det((F B)_I)^2 ∏_{i∈I}w_i,

where B=P H. Every tested metric entry also independently agrees with
the weighted column inner product. This checks full geometric values,
not just a determinant or a probability.

## 3. Coordinate compatibility

For W∈GL_r(Z) changing the saturated basis, P'=P W,
T'=W^-1 T, and G_p'=W^-1 G_p mod p^a; hence H' spans W^-1 L.
The reconstructed embedded lattice is the same. The chart Gram
transforms by G_S'=W^T G_S W, and the lattice covolume is preserved.
The implementation checks actual lattice basis inclusion and equal
finite index under W, before asserting equivalence.

For an ambient coordinate re-encoding A∈GL_n(Z), x'=A x,

    P'=A P, T'=T A^-1, M'=A^-T M A^-1.

Then P'^T M' P'=P^T M P and every coordinate Gram entry and the
covolume are exactly unchanged. Holding the numerical M fixed despite
an ambient re-encoding is generally wrong. The implementation uses
explicit elementary integral basis maps and their exact inverse,
checks both identity products and reconstructs the new atlas.

## 4. Sharp obstructions

* Missing primitive embedding: in Z³ take S1=<e1,e2> and S2=<e1,e3>,
  the identical local rank-2 chart L=2Z ⊕ Z and D=1. Each quotient
  S_i/L_i is Z/2, but the physical embedded point e3 is in the second
  and not the first. More generally, an off-span point N e_j has all
  zero modular residues at every listed prime, yet fails P T z=z.
  Thus no mere finite residue constraint can substitute for exact span.
* Nonprimitive chart: P=[2e1,e2] is rank-2 but gcd maximal minors is
  2; no integer left inverse exists. Interpreting its coordinate
  quotients as those in the saturation loses an integral index.
* Missing metric: hold P,H,D and all local modules fixed. M and 2M
  give identical arithmetic lattice, but every nonzero squared length
  doubles and squared covolume changes by 2^r. Neither arithmetic
  prime filtration nor embedded lattice alone determines the metric.
* Wrong metric transport: e.g. A=[[1,1],[0,1]] acting on coordinates,
  M'=A^-T A^-1 when M=I. Keeping M'=I instead changes lengths and angles.
  Some maps accidentally preserve the given metric (isometries), so
  those are not counted as negative detections.

## 5. Experimental scope and reproducibility

Run.py generates 16,000 distinct inputs, IDs48000–63999, split into four
disjoint files. 10,000 valid source-derived embedded lattices and 2,000
independent local-only chart families; 2,000 refusals (400 each: bad left
inverse, nonprimitive embedding, false Gram, non-positive metric,
missing prime); 2,000 paired counterexamples (1,000 embedding, 1,000
metric). Ambient dimension 3–5, rank 1–3, exact integers/fractions with
finite bounded prime-power support. Each positive has three independent
ambient membership probes, actual GL_r chart re-encoding, independent
Cramer's-rule coordinates, finite-index minor checks and exact weighted
Cauchy-Binet metric oracle. Replay.py adds the same-case full GL_n
ambient covariance, mixed-volume identity and explicit off-span
all-zero-residue negative witnesses, not new counted cases. Canonical
fixed-coordinate ambient HNF with reduced rational denominator and M
is used to establish uniqueness of the valid mathematical objects,
rather than merely different identifiers or generator presentations.
Paired counterexamples canonicalize both sides. Refusals are distinct
literal malformed inputs.

This is classical primitive lattice, CRT, Gram, and Cauchy-Binet
mathematics organized into a stronger executable geometry atlas.
The additional explicit metric/embedding constraints expose concrete
failure modes and define a constructive bridge; this is not a new
foundational arithmetic geometry theorem, does not glue arbitrary
nonarchimedean schemes to real places, and does not establish a full
absolute shtuka over Z.
