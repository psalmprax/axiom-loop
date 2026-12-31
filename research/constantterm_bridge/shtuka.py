"""Adapter for the three source clauses in the Constantterm bridge study."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys

CHALLENGE_SHA="7192667d9446d5714487fb3907e57df3184e74b949f0810ab0477fc7f0b54e1d"
BASE="91fe28bb09c20a22acb2413d4f656a30fd34bdf4"
BASE_FILES={
    "prism_descent.py":"4311d42d9f65fddc2132c4fbe500bfcdb50739aae7899e347682e35286c50a6f",
    "general_semilinear.py":"693fd227c1a1171b4ff84da3a4df58360af899ea7c4b7db8fee610076b98f6cd",
    "kisin_modules.py":"75c5a4ecb569a0e036c2f04d0d8f2b6d0a1c24071fca6fc48abf029cb8db80a4",
}


def run_study(repos):
    challenge=Path(repos["challenge"]).read_bytes()
    if hashlib.sha256(challenge).hexdigest()!=CHALLENGE_SHA:
        raise ValueError("Constantterm Challenge source pin mismatch")
    definitions=challenge.decode().splitlines()
    def anchors(required):
        out={}
        for prefix in required:
            found=[i+1 for i,line in enumerate(definitions) if (line==prefix if prefix=="def Universal : Prop :=" else line.startswith(prefix))]
            if len(found)!=1:raise ValueError(f"source anchor not unique: {prefix}")
            out[prefix]=found[0]
        return out
    verified={}
    for name,pin in BASE_FILES.items():
        data=subprocess.check_output(["git","-C",str(repos["loop"]),"show",f"{BASE}:research/partial-shtuka-bridge/{name}"])
        if hashlib.sha256(data).hexdigest()!=pin:raise ValueError("AXIOM baseline pin mismatch")
        verified[name]=pin
    tests=subprocess.check_output([sys.executable,str(Path(__file__).with_name("test_shtuka_models.py"))])
    checks=json.loads(tests)
    if len(checks)!=7 or any(not v for v in checks.values()):raise ValueError("failed test protocol")
    theorems={
      "Results.points_are_zeros_definition":{
        "status":"bounded_model_only",
        "source_anchors":anchors(["theorem points_are_zeros_definition :", "def PointsAreZeros :", "def ZerosArePoints :", "def HardExampleExists :", "def PresentationsExist :"]),
        "scope":"Smooth short Weierstrass curves over finite fields; exact point counts and reciprocal Frobenius-root moments over degree-one and degree-two extensions. Affine graph coordinate recovery, group law and Frobenius equivariance.",
        "missing":"ScalarsExist, arbitrary GaussianFoundations World and Cover, universal bundle presentations, canonical height Hilbert-space duality, HardFlag existence, analytic zeta/eigen multiplicities, quaternionic isometry and all other full quantified obligations. Finite-field zeta functions are not completed Riemann zeta.",
        "checks":{k:checks[k] for k in ("test_elliptic_points","test_point_graph_and_frobenius")},
      },
      "Results.shtukas_definition":{
        "status":"bounded_model_only",
        "source_anchors":anchors(["theorem shtukas_definition :", "def Shtukas :", "def LangTheoremOverIntegers ", "def RepresentationHasShtuka :", "def TheoremC :", "theorem κ_spec :"]),
        "scope":"Integral finite-level quadratic unramified descent; constructive A sigma(A)=I => A=G sigma(G)^(-1), no division by 2, checked reduction and tensor covariance. This models a finite descent identity analogous to Lang-type equations, not Challenge's ultrafilter Lang theorem.",
        "missing":"NoisesExist, HeightedPlaceSystem and model over all primes, Scaling.TheoremC over GalQ, representation shtuka uniqueness and bounded lattice axioms, LangTheoremOverIntegers for its adic/ultrafilter setup, positivity of all motives, crossing measures and thin nonemptiness.",
        "checks":{k:checks[k] for k in ("test_integral_lang","test_rank_one_exhaustive","test_nonunit_and_bad_frobenius")},
      },
      "Results.periodRings":{
        "status":"bounded_model_only",
        "source_anchors":anchors(["theorem periodRings :", "def Rings : Prop :=", "def Functors : Prop :=", "def Envelope : Prop :=", "def Universal : Prop :="]),
        "scope":"Free one-variable integral divided-power polynomial algebra and rational Laurent-polynomial monodromy toy B=Q[t,t^-1,L]; phi scales t,L by p, N=d/dL, exact kernel and surjectivity, affine actions commute.",
        "missing":"Actual Ainf/Acris/Bcris/Bst/BdR topology, p-adic and divided-power universal completion, Galois action and section, crystalline comparisons, constants/regularity, all admissibility/Weil-Deligne/filtration/weak admissibility/fully faithful functors. No field or ring embedding to Fontaine rings asserted.",
        "checks":{k:checks[k] for k in ("test_pd","test_period_ring_laws")},
      }
    }
    result={"passed":True,"scope":"three bounded executable models; no full Challenge theorem proved","sources":[{"name":"constantterm/gln Challenge.lean","commit":"2e2c0bfdd88e","sha256":CHALLENGE_SHA},{"name":"axiom-loop","commit":BASE,"files":verified}],"theorems":theorems}
    out=Path(repos["study_output"]);out.mkdir(parents=True,exist_ok=True)
    (out/"shtuka-results.json").write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    return result
