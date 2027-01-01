"""Exact Grassmannian, supported-pair ownership and sound bound regressions."""
from array import array
import itertools
import json
import os
from pathlib import Path
import tempfile
import unittest
from axiom_loop.nexus import partition_r6 as r
from axiom_loop.nexus import geometry_transfer_r6 as t

class R6PartitionTests(unittest.TestCase):
    def test_exact_grassmannian_cardinalities(self):
        for n,size in [(2,1),(3,21),(4,357),(22,1719361165673650598858661)]:
            self.assertEqual(r.pivot_blocks(n)[1],size)
            for k in [0,size-1,size//2]:
                a,b=r.plane_unrank(k,n)
                self.assertEqual(r.plane_rank(a,b,n),k)
                pts=r.projective_line(a,b)
                for x,y in itertools.combinations(pts,2):
                    for c,d in itertools.product((1,2,3),repeat=2):
                        self.assertEqual(r.plane_rank(r.sc(x,c),r.sc(y,d),n),k)
    def test_supported_pair_large_rank(self):
        n=1820943;size=n*(n-1)//2
        self.assertEqual(size,1657915794153)
        self.assertEqual(18*size,29842484294754)
        for k in [0,n-2,n-1,size-1,size//2]:
            self.assertEqual(r.pair_rank(*r.pair_unrank(k,n),n),k)
    def test_exact_owner_for_full_and_selected_domains(self):
        class TinyCatalog:
            def __init__(self):
                self.dirs=array("Q",sorted(r.projective_line(1,4)))
                self.sizes=array("B",[1,5,1,7,5])
            bucket_index=r.Catalog.bucket_index
            owner=r.Catalog.owner
        c=TinyCatalog()
        owner=(c.dirs[0],c.dirs[1])
        for a,b in itertools.combinations(c.dirs,2):
            self.assertEqual(c.owner(a,b)[0],owner)
        selected=[x for x,n in zip(c.dirs,c.sizes)if n>=5]
        for a,b in itertools.combinations(selected,2):
            self.assertEqual(c.owner(a,b,selected_only=True),(tuple(selected[:2]),tuple(selected)))
    def test_invalid_inputs_refused(self):
        for fn,args in [(r.plane_rank,(1,1)),(r.plane_rank,(0,1)),(r.plane_unrank,(-1,)),
                        (r.pair_unrank,(1,2)),(r.projective_line,(1,2))]:
            with self.assertRaises(ValueError):fn(*args)
    def test_actual_complete_catalog_and_bound(self):
        path=os.environ.get("NEXUS_R6_CATALOG")
        if not path:self.skipTest("actual rank-one catalog not provided")
        cat=r.Catalog(path);terms,*_=r.seed_terms();b=r.KernelBound(terms,cat)
        self.assertEqual(b.minimum(5,()),3)
        self.assertEqual(len(cat.dirs),1820943)
        # Actual singleton pair: one can have extra residual directions, so
        # only assert sound K=0 bound once a true zero kernel is measured.
        singles=[q for q,n in zip(cat.dirs,cat.sizes)if n==1][:128]
        for a,c in itertools.combinations(singles,2):
            v=b.assess(a,c)
            if v["kernel_rank"]==0:
                self.assertEqual(v["rank_lower_bound"],16);self.assertTrue(v["pruned"])
                break
        else:self.fail("no actual zero-kernel plane in fixed prefix")
    def test_optional_actual_receipt(self):
        path=os.environ.get("NEXUS_R6_PARTITION_RECEIPT")
        if not path:self.skipTest("actual R6 partition receipt not provided")
        x=json.loads(Path(path).read_text());self.assertTrue(x["passed"])
        self.assertEqual(x["catalog"]["actual_rank_one_points"],1863225)
        self.assertEqual(x["supported_pairs"]["panels"][0]["sound_bound_pruned_planes"],99958)
        self.assertEqual(x["selected_geometry_workflow"]["actual_unique_owned_planes"],62906)
        self.assertEqual(x["selected_geometry_workflow"]["actual_all_external_point_visits"],933781)
        self.assertEqual(x["selected_geometry_workflow"]["actual_duplicate_pairs_not_sent_to_solver"],997)
    def test_transfer_parent_binding_refuses_before_native(self):
        # Synthetic malformed parent wrappers used only as negative test.
        with tempfile.TemporaryDirectory()as d:
            root=Path(d);art=root/"study-artifacts"/"geometry_r6";art.mkdir(parents=True)
            (art/"two-lines.txt").write_text("deliberately wrong")
            for n in (602,603):
                (root/f"study-{n}.json").write_text(json.dumps({"unit_id":n,"evidence_id":f"{n:064x}",
                    "result":{"passed":True},"artifact_outputs":{"two-lines.txt":"0"*64}}))
            with self.assertRaisesRegex(ValueError,"not bound"):
                t.run_study({"r6_results_dir":str(root)})

if __name__=="__main__":unittest.main()
