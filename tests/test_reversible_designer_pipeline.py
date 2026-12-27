import unittest,copy
from axiom_loop.quantum import reversible_designer_pipeline as p,virtual_portfolio as vp
from apedp_dyn.vqc_batch_verifier import verify_reversible_window_splices

def motif(w):
    g=[]
    for j in range(5):
        c=[('CX',1,0),('CX',3,2)]+([('CX',4,5)] if j%2 else [('CX',5,4)])
        g+=c+[('CCX',0,2,4 if j%2 else 5)]+c[::-1]
    return [(op,*(w[i] for i in q)) for op,*q in g]

class PipelineTests(unittest.TestCase):
    def test_mixed_phase_preserving_full_state(self):
        n=8;g=[('H',i) for i in range(n)]+motif([0,2,3,4,5,7])+[('T',3),('H',4),('CZ',1,2)]+motif([0,1,2,5,6,7])+[('TDG',5),('H',2)]
        r=p.compile_circuit(n,g);self.assertEqual(r['improved_windows'],2);self.assertLess(r['selected_metrics']['weighted_cost'],r['baseline_metrics']['weighted_cost']);a,h=vp.dense_exact(n,g);b,k=vp.dense_exact(n,r['selected']);self.assertEqual(h,k);self.assertTrue((a==b).all())
    def test_large_width_local_composition_and_cap(self):
        n=64;g=[('H',0)]+motif([0,3,7,17,40,63])+[('T',17)]+motif([1,4,8,18,41,62])+[('H',18)];r=p.compile_circuit(n,g,window_budget=1);self.assertEqual(r['searched_windows'],1);self.assertEqual(r['unchanged_unsearched_windows'],1);self.assertEqual(r['improved_windows'],1)
        changed=copy.deepcopy(r['selected']);changed[0]=('X',0)
        with self.assertRaises(ValueError):verify_reversible_window_splices(n,r['source'],changed,r['candidate_splices'])
        bad=copy.deepcopy(r['candidate_splices']);bad[0]['start']=0
        with self.assertRaises(ValueError):verify_reversible_window_splices(n,r['source'],r['selected'],bad)

if __name__=='__main__':unittest.main()
