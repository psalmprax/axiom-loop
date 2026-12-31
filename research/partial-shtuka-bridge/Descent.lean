import Std

/- Formal algebra used in finite free descent. The projection is applied
   to the first coordinate of the triple overlap. Its right-linearity
   for factors on the last two coordinates is an explicit hypothesis. -/
namespace AxiomDescent

theorem projectedFrame {T D : Type} (mulT : T → T → T) (mulD : D → D → D)
    (project : T → D) (t01 t12 t02 : T) (transition : D)
    (cocycle : mulT t01 t12 = t02)
    (linear : ∀ a, project (mulT a t12) = mulD (project a) transition) :
    mulD (project t01) transition = project t02 := by
  rw [← linear, cocycle]

-- If B_i sigma(G_i) = G_i A_i (with sigma on the input frames), compatibility
-- with the transition identifies both descended matrices after cancellation.
theorem equalize {M : Type} (op : M → M → M)
    (assoc : ∀ a b c, op (op a b) c = op a (op b c))
    (b0 b1 g0 g1 s0 s1 a0 a1 t st : M)
    (frame : op g0 t = g1) (twisted : op s0 st = s1)
    (local0 : op b0 s0 = op g0 a0) (local1 : op b1 s1 = op g1 a1)
    (compat : op a0 st = op t a1)
    (cancel : ∀ r q, op r s1 = op q s1 → r = q) :
    b0 = b1 := by
  apply cancel
  calc
    op b0 s1 = op (op b0 s0) st := by rw [assoc, twisted]
    _ = op g0 (op a0 st) := by rw [local0, assoc]
    _ = op g1 a1 := by rw [compat, ← assoc, frame]
    _ = op b1 s1 := local1.symm

-- A polynomial monomial descends through a power cover exactly when
-- its exponent is divisible by the cover degree.
theorem powerSupport (i d : Nat) :
    i % d = 0 ↔ (i / d) * d = i := by
  have h := Nat.mod_add_div i d
  rw [Nat.mul_comm d] at h
  omega

#print axioms projectedFrame
#print axioms equalize
#print axioms powerSupport
end AxiomDescent
