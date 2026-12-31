import Std

/- On each ascending/descending pair of permutation basis elements the
   simple generator acts by (a,b) ↦ (q b, a+(q-1)b). -/
namespace AxiomHecke
abbrev V := Int × Int
def T (q : Int) (v : V) : V := (q * v.2, v.1 + (q - 1) * v.2)
def plus (v w : V) : V := (v.1 + w.1, v.2 + w.2)
def scale (s : Int) (v : V) : V := (s * v.1, s * v.2)
def positive (q : Int) (v : V) := plus (T q v) v
def negative (q : Int) (v : V) := plus (scale q v) (scale (-1) (T q v))

theorem quadratic (q : Int) (v : V) :
    T q (T q v) = plus (scale q v) (scale (q - 1) (T q v)) := by
  simp [T, plus, scale, Int.mul_add, Int.mul_left_comm, Int.mul_comm,
    Int.mul_assoc, Int.add_assoc, Int.add_comm, Int.add_left_comm]

theorem eigenPlus (q : Int) (v : V) :
    T q (positive q v) = scale q (positive q v) := by
  have h : (positive q v).1 = (positive q v).2 := by
    simp [positive, plus, T, Int.sub_mul]
    omega
  apply Prod.ext
  · exact congrArg (q * ·) h.symm
  · change (positive q v).1 + (q-1) * (positive q v).2 = q * (positive q v).2
    rw [h, Int.sub_mul, Int.one_mul]
    omega

theorem eigenMinus (q : Int) (v : V) :
    T q (negative q v) = scale (-1) (negative q v) := by
  have h : (negative q v).1 = -(q * (negative q v).2) := by
    have e : (negative q v).2 = v.2 - v.1 := by
      simp [negative, plus, scale, T, Int.sub_mul]
      omega
    rw [e, Int.mul_sub]
    simp [negative, plus, scale, T]
    omega
  apply Prod.ext
  · change q * (negative q v).2 = -1 * (negative q v).1
    rw [h]
    simp
  · change (negative q v).1 + (q-1) * (negative q v).2 = -1 * (negative q v).2
    rw [h, Int.sub_mul, Int.one_mul]
    omega

theorem recover (q : Int) (v : V) :
    plus (positive q v) (negative q v) = scale (q+1) v := by
  apply Prod.ext <;> simp [positive, negative, plus, scale, Int.add_mul] <;> omega

#print axioms quadratic
#print axioms eigenPlus
#print axioms eigenMinus
#print axioms recover
end AxiomHecke
