import Std

/- Integral identities used in the GL(2) transfer and the companion
   Frobenius module. Coefficients do not require a splitting field. -/
namespace AxiomTransfer

-- On the basis x², xy, y² the middle diagonal entry is ad + bc.
def symTrace (a b c d : Int) := a*a + (a*d + b*c) + d*d
def determinant (a b c d : Int) := a*d - b*c

theorem tensorTrace (a b c d : Int) :
    (a+d)*(a+d) = symTrace a b c d + determinant a b c d := by
  simp only [symTrace, determinant, Int.add_mul, Int.mul_add, Int.mul_comm d a]
  omega

-- On the augmentation plane in a three-point permutation module.
inductive Cycle where
  | split
  | transposition
  | threeCycle

def roots : Cycle → Int
  | .split => 3
  | .transposition => 1
  | .threeCycle => 0

def action : Cycle → Int × Int × Int × Int
  | .split => (1,0,0,1)
  | .transposition => (0,1,1,0)
  | .threeCycle => (-1,-1,1,0)

def sign : Cycle → Int
  | .transposition => -1
  | _ => 1

theorem localCharacter (g : Cycle) :
    let (a,b,c,d) := action g
    a+d = roots g - 1 ∧ determinant a b c d = sign g ∧
      symTrace a b c d = 1 + (a+d) := by
  cases g <;> decide

-- The linearization [[0,E],[1,0]] supplies its own scaled inverse.
-- This is ordinary matrix composition, not the semilinear square.
def block (e : Int) (v : Int × Int) := (e*v.2,v.1)

theorem scaledInverse (e : Int) (v : Int × Int) :
    block e (block e v) = (e*v.1,e*v.2) := by
  rfl

#print axioms tensorTrace
#print axioms localCharacter
#print axioms scaledInverse
end AxiomTransfer
