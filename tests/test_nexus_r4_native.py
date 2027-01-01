"""Public algebra and fail-closed native receipt checks; private replay optional."""
import copy,json,os,tempfile,unittest
from pathlib import Path
try:
    from axiom_loop.nexus.quantum_r4 import check_receipt
except ModuleNotFoundError:
    from quantum_r4 import check_receipt
def gf(a,b):
    z=0
    while b:
        if b&1:z^=a
        b>>=1;a<<=1
        if a&4096:a^=0x1053
    return z
def power(a,n):
    y=1
    while n:
        if n&1:y=gf(y,a)
        a=gf(a,a);n>>=1
    return y
class QuantumR4Tests(unittest.TestCase):
    def test_exact_endpoint_reciprocal_identity(self):
        import random
        rng=random.Random(310431)
        admitted=refused=0
        for i in range(512):
            heads=[rng.randrange(4096)for k in range(32)]
            n,d=rng.randrange(4096),1
            for p in heads:n,d=d^gf(p,n),n
            if n==0:refused+=1;continue
            u,v=1,gf(d,power(n,4094))
            for p in reversed(heads):u,v=v,u^gf(p,v)
            self.assertEqual(gf(v,n),1);admitted+=1
        self.assertGreater(admitted,500)
        # Dirty borrowed d0 changes inverse identity; zero guard is material.
        n,d=3,7
        heads=[rng.randrange(4096)for k in range(32)]
        for p in heads:n,d=d^gf(p,n),n
        self.assertNotEqual(n,0);u,v=1,gf(d,power(n,4094))
        for p in reversed(heads):u,v=v,u^gf(p,v)
        self.assertEqual(gf(v,n),7);self.assertNotEqual(gf(v,n),1)
    def test_component_not_full_decoder(self):
        with tempfile.TemporaryDirectory()as d:
            base={"passed":True,"width":887,"complete_decoder":False,"admitted":False}
            for k,v in (("width",889),("complete_decoder",True),("admitted",True),("passed",False)):
                bad={**base,k:v}
                with self.assertRaisesRegex(ValueError,"escaped scope"):check_receipt(bad,Path(d))
    def test_adversarial_receipt_coverage_refused(self):
        r={"passed":True,"width":887,"complete_decoder":False,"admitted":False,"total_lanes":8624}
        with tempfile.TemporaryDirectory()as d:
            with self.assertRaisesRegex(ValueError,"coverage differs"):check_receipt(r,Path(d))
    @unittest.skipUnless(os.environ.get("NEXUS_R4_QUANTUM_OUTPUT"),"private run not supplied")
    def test_private_receipt_and_tamper(self):
        out=Path(os.environ["NEXUS_R4_QUANTUM_OUTPUT"])
        r=json.loads((out/"terminal-redundant-receipt.json").read_bytes());check_receipt(r,out)
        for k,v in (("r2_new_cost",14331),("zero_nB_guard_refusals",0),("inverse_invariant_checks",0)):
            bad={**r,k:v}
            with self.assertRaises(ValueError):check_receipt(bad,out)
        bad=copy.deepcopy(r);bad["rows"][0]["phase_errors"]=1
        with self.assertRaisesRegex(ValueError,"signed replay failed"):check_receipt(bad,out)
if __name__=="__main__":unittest.main()
