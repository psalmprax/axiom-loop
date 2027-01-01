"""Scoped source-bound finite cover/curvature/section regression checks."""
import importlib.util
import json
import os
from pathlib import Path
import unittest

P=Path(__file__).resolve().parents[1]/"research"/"constantterm_bridge"/"covers.py"
SPEC=importlib.util.spec_from_file_location("ct_covers_test",P)
c=importlib.util.module_from_spec(SPEC);SPEC.loader.exec_module(c)

class CoversTests(unittest.TestCase):
    def test_literal_noncommuting_curvature_and_direct_jet(self):
        q=(1,1);A=[[(0,1),(1,)],[(2,1),(3,)]]
        for p in (2,3,5,7,11):
            B,D=c.check_higher(q,A,p)
            for x in range(p):
                if c.evaluate(q,x,p):self.assertEqual(c.jet_connection(q,A,p,x),[[c.rational_at(z,x,p)for z in row]for row in D])
            f=c.Rat((1,1),(1,),p)
            self.assertEqual(c.direct_curvature(B,p,f),c.rmatscale(D,f**p))
    def test_kummer_bad_reduction_and_nonzero(self):
        _,d=c.check_higher((0,3),[[[2]]],5);self.assertTrue(c.zero_matrix(d))
        _,d=c.check_higher((1,),[[[1]]],5);self.assertFalse(c.zero_matrix(d))
        with self.assertRaises(ValueError):c.check_higher((0,3),[[[2]]],3)
    def test_section_and_kernel_conjugacy(self):
        good,classes=c.finite_sections(5,2,4)
        self.assertEqual(good,list(range(5)));self.assertEqual(len(classes),1)
        self.assertEqual(c.central_sections(4,2),[])
        self.assertTrue(c.central_sections(5,2))
    def test_tower_lift_obstruction(self):
        a,_=c.finite_sections(2,2,1);b,_=c.finite_sections(4,2,1)
        self.assertIn(1,a);self.assertFalse(any(x%2==1 for x in b))
    def test_nonsplit_heisenberg_and_finite_surface(self):
        G,mul,inv,e=c.heis(2)
        self.assertEqual(c.comm((1,0,1),(0,1,1),mul,inv),(0,0,1))
        self.assertEqual(c.surface_count(G,mul,inv,e,1,0),(64,40))
    def test_dihedral_frobenius_charpoly(self):
        p=7;n=3;z=c.primitive_root(p)**2%p
        A=c.rep((1,0),n,1,z,p);B=c.rep((0,1),n,1,z,p)
        self.assertEqual(c.charpoly(A,p),c.roots_poly([z,pow(z,-1,p)],p))
        self.assertEqual(c.charpoly(B,p),c.roots_poly([1,p-1],p))
        self.assertEqual(c.charpoly(c.tensor(A,B),p),c.roots_poly([z,-z%p,pow(z,-1,p),-pow(z,-1,p)%p],p))
    def test_partition(self):
        self.assertEqual(c.interval_certificate(288)["actual_interval_members_checked"],288)
        with self.assertRaises(ValueError):c.interval_certificate(0)
    def test_optional_source_and_receipt(self):
        path=os.environ.get("NEXUS_CONSTANTTERM_COVERS_RECEIPT")
        if not path:self.skipTest("covers receipt not supplied")
        d=json.loads(Path(path).read_text());self.assertTrue(d["passed"])
        self.assertEqual(set(d["theorems"]),set(c.THEOREMS))
        self.assertTrue(all(not x["full_general_proof"]for x in d["theorems"].values()))
        self.assertEqual(d["theorems"][c.THEOREMS[1]]["evidence"]["literal_source_higher_vs_direct_iterated"],288)
        self.assertEqual(d["theorems"][c.THEOREMS[2]]["evidence"]["actual_etale_cover_fibres"],401)
        self.assertEqual(d["theorems"][c.THEOREMS[0]]["evidence"]["hyperbolic_curve_existence"]["genus_by_Riemann_Hurwitz"],2)
        self.assertEqual(sum(len(x["exact_named_reference_matrix"])for x in d["theorems"].values()),73)

if __name__=="__main__":unittest.main()
