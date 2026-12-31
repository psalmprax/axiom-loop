import Std

/- Scoped algebraic identities used by finite curve/motive realizations.
No statement about arbitrary Galois representations, roots of L-functions,
or Fontaine period rings is proved here. -/
namespace ConstantTermMotiveExamples

-- Assuming the two squared magnitudes are already pure of the indicated
-- nonnegative integer weights, their product has the summed weight.
theorem productSquaredMagnitude (q w v a b : Nat)
    (ha : a = q ^ w) (hb : b = q ^ v) :
    a * b = q ^ (w + v) := by
  rw [ha, hb, Nat.pow_add]

-- Point counts of two elliptic curves with traces a,b multiply to the
-- alternating trace on the proposed product cohomology. This is only
-- the integral trace identity; geometric identification is external.
theorem productPointTrace (q a b : Int) :
    (1+q-a)*(1+q-b) =
    1 - (a+b) + (2*q+a*b) - q*(a+b) + q*q := by
  simp only [Int.sub_mul, Int.mul_sub, Int.add_mul, Int.mul_add,
    Int.one_mul, Int.mul_one, Int.mul_comm b q, Int.mul_comm a q]
  omega

-- Standard multiplicative local model on two coordinates.
def phi (q s : Int) (v : Int × Int) : Int × Int :=
  (s*v.1, (s*q)*v.2)

def mono (v : Int × Int) : Int × Int := (v.2, 0)

def scale (q : Int) (v : Int × Int) : Int × Int := (q*v.1, q*v.2)

theorem weightMonodromyRelation (q s : Int) (v : Int × Int) :
    scale q (phi q s (mono v)) = mono (phi q s v) := by
  cases v
  simp [scale, phi, mono, Int.mul_assoc, Int.mul_left_comm, Int.mul_comm]

theorem monodromySquareZero (v : Int × Int) :
    mono (mono v) = (0,0) := by
  rfl

#print axioms productSquaredMagnitude
#print axioms productPointTrace
#print axioms weightMonodromyRelation
#print axioms monodromySquareZero
end ConstantTermMotiveExamples
