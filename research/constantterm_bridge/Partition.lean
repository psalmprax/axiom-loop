import Std

namespace ConstantTermPartition

/-- Floor partition of a finite, exactly ranked domain. -/
def boundary (N K i : Nat) : Nat := N * i / K

def member (N K i x : Nat) : Prop := boundary N K i ≤ x ∧ x < boundary N K (i+1)

theorem monotone (N K i j : Nat) (hK : 0 < K) (h : i ≤ j) :
    boundary N K i ≤ boundary N K j := by
  unfold boundary
  apply (Nat.le_div_iff_mul_le hK).2
  exact Nat.le_trans (Nat.div_mul_le_self (N * i) K) (Nat.mul_le_mul_left N h)

theorem prefixCoverage (N K w x : Nat) (hx : x < boundary N K w) :
    ∃ i, i < w ∧ member N K i x := by
  induction w with
  | zero => simp [boundary] at hx
  | succ w ih =>
    by_cases h : x < boundary N K w
    · obtain ⟨i, hi, hm⟩ := ih h
      exact ⟨i, Nat.lt_trans hi (Nat.lt_succ_self w), hm⟩
    · exact ⟨w, Nat.lt_succ_self w, Nat.le_of_not_gt h, hx⟩

theorem coverage (N K x : Nat) (hK : 0 < K) (hx : x < N) :
    ∃ i, i < K ∧ member N K i x := by
  apply prefixCoverage N K K x
  simpa [boundary, Nat.mul_div_cancel N hK] using hx

theorem disjoint (N K i j x : Nat) (hK : 0 < K) (h : i < j)
    (hi : member N K i x) : ¬ member N K j x := by
  intro hj
  have hb := monotone N K (i+1) j hK (Nat.succ_le_of_lt h)
  exact Nat.not_lt_of_ge (Nat.le_trans hb hj.1) hi.2

theorem uniqueOwner (N K i j x : Nat) (hK : 0 < K)
    (hi : member N K i x) (hj : member N K j x) : i = j := by
  rcases Nat.lt_trichotomy i j with h | h | h
  · exact False.elim (disjoint N K i j x hK h hi hj)
  · exact h
  · exact False.elim (disjoint N K j i x hK h hj hi)

/-- Coverage of a list cannot survive omission of a known required item. -/
theorem omissionRefused {α : Type} (wanted supplied : List α) (a : α)
    (ha : a ∈ wanted) (hb : a ∉ supplied) : ¬ (∀ x, x ∈ wanted ↔ x ∈ supplied) := by
  intro h
  exact hb ((h a).mp ha)

#print axioms monotone
#print axioms prefixCoverage
#print axioms coverage
#print axioms disjoint
#print axioms uniqueOwner
#print axioms omissionRefused
end ConstantTermPartition
