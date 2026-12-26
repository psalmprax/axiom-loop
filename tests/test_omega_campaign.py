import json,tempfile,unittest,random
from pathlib import Path
from axiom_loop.research.omega_campaign import Campaign,Journal,costs,design_probe,digest
from axiom_loop.quantum.model import Circuit
from axiom_loop.quantum.verify import certify
from scientia_x.omega_affine_discovery import distance_table,shortest_path,conjecture
from apedp_dyn.omega_affine_certificate import prove_distances,falsify_affine
from axiom_gtc.omega_affine_compiler import gaussian,compile_affine
from omega.omega_probe_design import choose_probe

class OmegaTests(unittest.TestCase):
    def test_graph_cardinalities_and_proof(self):
        for n,size in ((1,1),(2,6),(3,168),(4,20160)):
            table,edges=distance_table(n);p=prove_distances(n,table)
            self.assertEqual(p['states'],size);self.assertEqual(p['edge_checks'],edges)
    def test_graph_mutation(self):
        t=dict(distance_table(3)[0]);k=next(k for k in t if t[k]);t[k]+=10
        with self.assertRaises(ValueError):prove_distances(3,t)
    def test_graph_path_versus_gaussian(self):
        for n in (2,3,4):
            table,_=distance_table(n)
            for rows in list(table)[::max(1,len(table)//128)]:
                path=shortest_path(rows);self.assertEqual(len(path),table[rows]);self.assertLessEqual(len(path),len(gaussian(rows)))
                claim=dict(rows=rows,offset=0,phase_mask=0,phase_constant=0)
                self.assertEqual(len(compile_affine(claim,path,range(n))),len(path))
    def test_sparse_conjecture_counterexample(self):
        oracle=lambda x:(x, int(x&3==3))
        c=conjecture(3,oracle);r=falsify_affine(3,c,oracle)
        self.assertEqual(r['status'],'COUNTEREXAMPLE');self.assertEqual(r['input'],3)
    def test_phase_and_dirty_scratch(self):
        ref=Circuit((0,1,2),(),(('CZ',0,1),));result=Campaign().run(ref)
        self.assertEqual(result['claim_verdict']['status'],'COUNTEREXAMPLE');self.assertEqual(result['selected'],ref.data())
        with self.assertRaises(ValueError):Campaign().run(Circuit((0,1),(1,),(('X',1),)))
    def test_source_retention_and_exact_certificates(self):
        r=Circuit((0,1,2,3),(),(('CX',0,1),('CX',1,2),('CX',2,3),('CX',0,1),('CX',1,2),('CX',3,2),('Z',1),('X',0)))
        c=Campaign().run(r);self.assertEqual(certify(r,Circuit.from_data(c['selected'])).status,'EXACT')
        self.assertTrue(all(x<=y for x,y in zip(c['selected_cost'],c['source_cost'])))
        self.assertFalse(c['external_competition_verified'])
    def test_budget_fallback(self):
        ref=Circuit((0,1,2,3),(),(('SWAP',0,1),('CX',1,2),('CX',2,3)))
        c=Campaign(edge_budget=0);r=c.run(ref);self.assertEqual(c.edge_work,0);self.assertIsNone(r['graph'])
    def test_journal_replay_and_transfer(self):
        r=Circuit((0,1,2,3),(),(('CX',0,1),('CX',1,2),('CX',2,3),('CX',0,1),('CX',1,2),('CX',3,2)))
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'journal';j=Journal(p);a=Campaign(journal=j).run(r)
            j=Journal(p);self.assertIsNotNone(j.transfer(a['claim']['rows']))
            b=Campaign(edge_budget=0,journal=j).run(Circuit(r.wires,(),r.gates+(('X',0),)))
            self.assertIn('memory',[x['route'] for x in b['candidates']]);self.assertEqual(Journal(p).events[-1]['route'],b['route'])
            doc=json.loads(p.read_text());doc['events'][0]['selected']['gates']=[['NEG']]
            p.write_text(json.dumps(doc));self.assertRaises(ValueError,Journal,p)
    def test_rehashed_false_certificate_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'j';Campaign(journal=Journal(p)).run(Circuit((0,1),(),(('CX',0,1),)))
            doc=json.loads(p.read_text());e=doc['events'][0];e['selected']['gates']=[];e['hash']=digest({k:v for k,v in e.items() if k!='hash'});p.write_text(json.dumps(doc))
            with self.assertRaises(ValueError):Journal(p)
    def test_minimax_probe(self):
        pred=((0,0,1,1),(0,1,0,1),(0,0,0,1));r=choose_probe(pred,(1,1,5),range(4));self.assertEqual(r['worst_cost'],2)
        self.assertEqual(choose_probe(((0,0),),(1,),(0,1))['status'],'UNRESOLVED')
        self.assertIsNotNone(design_probe(4)['probe_input'])
