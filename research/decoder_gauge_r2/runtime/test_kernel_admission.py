import copy
import unittest
from kernel_admission import *

def program(w,g,clean=()):
    return {"abi":VERSION,"wires":w,"clean":list(clean),"gates":g}

class AdmissionTests(unittest.TestCase):
    def setUp(self):
        # two shared-product CCX -> one CCX and two CX, plus the same CX inverse
        # exact for arbitrary dirty target inputs; cancel redundant X pairs
        self.a=program(4,[["CCX",0,1,2],["CCX",0,1,3],["X",0],["X",0]])
        self.b=program(4,[["CX",2,3],["CCX",0,1,2],["CX",2,3]])
        self.sha=parse(self.a).hash
    def test_exact_dispatch(self):
        k,r=dispatch(self.a,self.b,self.sha)
        self.assertTrue(k.used_candidate)
        self.assertEqual(r["candidate_cost"]["t_like"],1)
        self.assertEqual(r["proof"]["checked"],sum(comb(4,j) for j in range(3)))
        for x in range(16):self.assertEqual(k.execute(x),concrete(parse(self.a),x))
    def test_phase_not_classical_only(self):
        b=copy.deepcopy(self.b);b["gates"].append(["Z",0])
        k,r=dispatch(self.a,b,self.sha)
        self.assertFalse(k.used_candidate);self.assertIn("ANF",r["reason"])
    def test_wrong_digest_aborts(self):
        with self.assertRaises(ValueError):dispatch(self.a,self.b,"0"*64)
    def test_alias_bool_bad_abi(self):
        for g in (["CCX",0,0,2],["CX",True,2],["H",0],["CX",0,4]):
            b=program(4,[g]);self.assertFalse(admit(self.a,b,self.sha)["passed"])
    def test_clean_restoration(self):
        a=program(4,[["CCX",0,1,3],["CCX",0,1,3]],(3,))
        b=program(4,[],(3,))
        k,r=dispatch(a,b,parse(a).hash)
        self.assertTrue(k.used_candidate)
        with self.assertRaises(ValueError):k.execute(8)
        a=program(4,[["CCX",0,1,3],["X",3],["CCX",0,1,3]],(3,))
        b=program(4,[["X",3]],(3,))
        self.assertFalse(admit(a,b,parse(a).hash)["passed"])
    def test_no_cost_regression(self):
        a=program(4,[["CCX",0,1,2],["CCX",0,1,3]])
        r=admit(a,self.b,parse(a).hash);self.assertFalse(r["passed"])
    def test_known_mutation_negative(self):
        b=copy.deepcopy(self.b);b["gates"][1][1]=3
        self.assertFalse(admit(self.a,b,self.sha)["passed"])
    def test_candidate_immutable(self):
        k,r=dispatch(self.a,self.b,self.sha);self.b["gates"][0][1]=0
        self.assertEqual(k.kernel.hash,r["candidate_sha256"])

if __name__=="__main__":unittest.main()

class CapabilityTests(unittest.TestCase):
    def test_domain_and_effects(self):
        from model_capability import MODEL,GF4096,R1_BANK,dispatch_capability
        for other in (GF4096,R1_BANK,MODEL):
            result=dispatch_capability(MODEL,other)
            self.assertFalse(result["candidate_admitted"])
            if other!=MODEL:self.assertIn("domain",result["mismatches"])
    def test_explicit_cost_policy_and_swap(self):
        a=program(4,[["CCX",0,1,2],["CCX",0,1,3]])
        b=program(4,[["CX",2,3],["CCX",0,1,2],["CX",2,3]])
        self.assertFalse(admit(a,b,parse(a).hash)["passed"])
        self.assertTrue(admit(a,b,parse(a).hash,max_extra_gates=1)["passed"])
        self.assertFalse(admit(a,b,parse(a).hash,max_extra_gates=True)["passed"])
        x=program(4,[["CCX",0,1,2],["SWAP",0,3],["CCX",3,1,2]])
        y=program(4,[["SWAP",0,3]])
        self.assertTrue(admit(x,y,parse(x).hash)["passed"])
    def test_independent_replay_budget_fails_closed(self):
        # Cascading controls create a high syntactic degree over many inputs;
        # identity pairs cancel algebraically, but exact independent replay
        # would exceed its low-weight budget. No unsafe acceptance.
        g=[["CCX",i,i+1,i+2] for i in range(20)]
        a=program(24,g+g[::-1]);b=program(24,[])
        x=admit(a,b,parse(a).hash)
        self.assertFalse(x["passed"])
        self.assertIn("budget",x["reason"])
