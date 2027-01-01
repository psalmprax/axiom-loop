import Std
set_option autoImplicit false

/-! Scoped, independent arithmetic certificates; no Challenge theorem imported
or discharged. The integer coefficient identity lifts to every characteristic
zero field and certifies the squarefree quintic used in the genus-two example.
-/
namespace ConstantTerm.CoversScoped

def coef (a : List Int) (i : Nat) : Int := a[i]?.getD 0

def conv (a b : List Int) (k : Nat) : Int :=
  (List.range (k+1)).foldl (fun s i => s + coef a i * coef b (k-i)) 0

def f : List Int := [1,-1,0,0,0,1]
def df : List Int := [-1,0,0,0,5]
def witnessA : List Int := [3125,2500,2000,1600]
def witnessB : List Int := [256,-625,-500,-400,-320]

def bezoutCoefficients : List Int :=
  (List.range 10).map fun k => conv witnessA f k + conv witnessB df k

theorem squarefreeBezoutCoefficients :
    bezoutCoefficients = [2869,0,0,0,0,0,0,0,0,0] := by decide

theorem squarefreeConstantNonzero : (2869 : Int) ≠ 0 := by decide

theorem kummerExponentIdentity (m r : Int) :
    (m-1)-(r-1)=m-r := by omega

-- Additive/multiplicative tangent identity in the commutative dual-number
-- model Z[epsilon]/epsilon², keeping constant and epsilon coefficient.
def dm (a b : Int × Int) : Int × Int :=
  (a.1*b.1, a.1*b.2 + a.2*b.1)

def ds (a b : Int × Int) : Int × Int := (a.1-b.1,a.2-b.2)

theorem determinantDualTwo (a b c d : Int) :
    ds (dm (1,a) (1,d)) (dm (0,b) (0,c)) = (1,a+d) := by
  simp [ds,dm,Int.add_comm]

#print axioms squarefreeBezoutCoefficients
#print axioms squarefreeConstantNonzero
#print axioms kummerExponentIdentity
#print axioms determinantDualTwo
end ConstantTerm.CoversScoped
