import Std
namespace CCXDescent
-- Exact Boolean component identities; not claims of general Langlands descent.
def bx (a b : Bool) : Bool := xor a b
def prod (a b : Bool) : Bool := a && b

theorem distribute_selector (s a b : Bool) :
    prod s (bx a b) = bx (prod s a) (prod s b) := by
  cases s <;> cases a <;> cases b <;> decide

theorem controlled_swap (s a b : Bool) :
    let b1 := bx b a
    let a1 := bx a (prod s b1)
    let b2 := bx b1 a1
    (a1, b2) = if s then (b,a) else (a,b) := by
  cases s <;> cases a <;> cases b <;> decide

theorem target_fanout (s a t u : Bool) :
    let u1 := bx u t
    let t1 := bx t (prod s a)
    let u2 := bx u1 t1
    (t1,u2) = (bx t (prod s a),bx u (prod s a)) := by
  cases s <;> cases a <;> cases t <;> cases u <;> decide

theorem dirty_product (s a d z : Bool) :
    bx (bx z (prod s (bx d a))) (prod s d) = bx z (prod s a) := by
  cases s <;> cases a <;> cases d <;> cases z <;> decide

theorem hmr_phase (s a m : Bool) :
    bx (prod m (prod s a)) (prod m (prod s a)) = false := by
  cases s <;> cases a <;> cases m <;> decide

#print axioms distribute_selector
#print axioms controlled_swap
#print axioms target_fanout
#print axioms dirty_product
#print axioms hmr_phase
end CCXDescent
