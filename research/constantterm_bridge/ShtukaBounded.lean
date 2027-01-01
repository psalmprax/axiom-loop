import Std

/-!
Kernel-checked identities used by the bounded quadratic descent construction.
Abstract underlying module operations are explicit. This is not a proof of
Constantterm/gln's ShtukaTheory.LangTheoremOverIntegers.
-/

namespace ShtukaBounded

variable {V : Type} (add sub : V → V → V)

/-- The trace of an additive involution is fixed, without division by two. -/
theorem trace_fixed
    (F : V → V)
    (comm : ∀ x y, add x y = add y x)
    (linear : ∀ x y, F (add x y) = add (F x) (F y))
    (invol : ∀ v, F (F v) = v)
    (v : V) :
    F (add v (F v)) = add v (F v) := by
  rw [linear, invol, comm (F v) v]

/-- Specialize trace descent to the additive composite A ∘ σ and its
    explicit cocycle identity. Neither σ nor A is assumed invertible;
    the cocycle suffices for the composite involution. -/
theorem semilinear_trace_fixed
    (A σ : V → V)
    (comm : ∀ x y, add x y = add y x)
    (Aadd : ∀ x y, A (add x y) = add (A x) (A y))
    (σadd : ∀ x y, σ (add x y) = add (σ x) (σ y))
    (cocycle : ∀ v, A (σ (A (σ v))) = v)
    (v : V) :
    A (σ (add v (A (σ v)))) = add v (A (σ v)) := by
  apply trace_fixed add (fun x => A (σ x)) comm
  · intro x y
    rw [σadd, Aadd]
  · exact cocycle

/-- Recover a gauge factorization from the exact invariant-column relation.
    G and σG are linear operators in the application, and σGinv is a
    right inverse of σG. This identity proves the cancellation step,
    without assuming an abstract Lang theorem. -/
theorem gauge_cancellation
    (A G σG σGinv : V → V)
    (fixed : ∀ v, A (σG v) = G v)
    (right_inv : ∀ v, σG (σGinv v) = v)
    (v : V) :
    A v = G (σGinv v) := by
  calc
    A v = A (σG (σGinv v)) := by rw [right_inv]
    _ = G (σGinv v) := fixed _

/-- Entrywise trace recovery for the two-column construction. The assumptions
    are exactly the distributivity, common-summand subtraction, difference
    of scalars, and inverse-of-difference action laws of the module.
    In the quadratic local ring the scalar x has conjugate y=σ(x), and
    y-x is a unit. The theorem derives the span witness rather than
    presupposing the fixed columns span. -/
theorem two_trace_columns_span
    {R : Type} (minus : R → R → R) (smul : R → V → V)
    (x y invDifference : R)
    (distrib : ∀ a u v, smul a (add u v) = add (smul a u) (smul a v))
    (cancel : ∀ a b c, sub (add a c) (add b c) = sub a b)
    (difference : ∀ a b v, sub (smul a v) (smul b v) = smul (minus a b) v)
    (unit : ∀ v, smul invDifference (smul (minus y x) v) = v)
    (v w : V) :
    smul invDifference
      (sub (smul y (add v w)) (add (smul x v) (smul y w))) = v := by
  rw [distrib, cancel, difference, unit]

end ShtukaBounded

#print axioms ShtukaBounded.trace_fixed
#print axioms ShtukaBounded.semilinear_trace_fixed
#print axioms ShtukaBounded.gauge_cancellation
#print axioms ShtukaBounded.two_trace_columns_span
