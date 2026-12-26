import json,random,tempfile,unittest
from pathlib import Path
from axiom_loop.research.omega_nonlinear_campaign import *
from axiom_loop.research.omega_global_pairs import optimize,may_cross
from apedp_dyn.omega_nonlinear_certificate import lean_source
from axiom_loop.quantum import synthesis

class NonlinearTests(unittest.TestCase):
    def test_graph_complete_and_corrupted(self):
        p=graph_proof(3);self.assertEqual(p['states'],40320);self.assertEqual(p['edge_checks'],604800)
        d,_,_=sx.distance_table(3);bad=dict(d);k=next(k for k in bad if bad[k]!=(0,0));bad[k]=(0,0)
        with self.assertRaises(ValueError):ap.check_distances(3,bad)
    def test_graph_path_cost(self):
        d,_,_=sx.distance_table(3);rng=random.Random(920)
        for p in rng.sample(list(d),256):
            route=sx.shortest_path(p);self.assertEqual(cost(route),d[p])
            self.assertEqual(tuple(gtc.value_step(x,('X',0)) for x in range(8)),sx.perm_gate(('X',0),3))
            state=tuple(range(8))
            for g in route:state=tuple(gtc.value_step(x,g) for x in state)
            self.assertEqual(state,p)
    def test_nonlinear_discovery(self):
        ref=(('CCX',0,1,2),('CCZ',0,1,2),('CX',2,1))
        c=Circuit((0,1,2),(),ref)
        def obs(x):
            y,_,p=evaluate(c,x);return sum(v<<i for i,(_,v) in enumerate(y)),p
        claim=sx.conjecture(3,obs);self.assertTrue(any(m.bit_count()==2 for r in claim['outputs'] for m in r))
        self.assertIn(7,claim['phase'])
    def test_phase_synthesis(self):
        path=(('CCX',0,1,2),)
        ref=(('CCX',0,1,2),('CZ',0,2))
        c=Circuit((0,1,2),(),ref)
        target=sum(evaluate(c,x)[2]<<x for x in range(8))
        route=gtc.phase_path(3,path,target)
        self.assertEqual(exact(3,ref,route).status,'EXACT')
        self.assertEqual(cost(route)[0],1)
    def test_allow_clifford_growth(self):
        a=(('CCX',0,1,3),('CCX',0,2,3))
        b,_,_=propose(4,a)
        self.assertEqual(cost(b)[0],1);self.assertGreater(len(b),len(a))
        self.assertEqual(exact(4,a,b).status,'EXACT')
    def test_general_affine_product(self):
        # Output nonlinear direction has weight two, not a pure shear.
        s=(('CCX',0,1,2),('CCX',0,1,3),('CX',3,1),('X',0))
        c=Circuit((0,1,2,3),(),s)
        def obs(x):
            y,_,p=evaluate(c,x);return sum(v<<i for i,(_,v) in enumerate(y)),p
        claim=sx.conjecture(4,obs);b=gtc.affine_product(claim,4)
        self.assertIsNotNone(b);self.assertEqual(cost(b)[0],1);self.assertEqual(exact(4,s,b).status,'EXACT')
    def test_sign_error_rejected(self):
        self.assertEqual(exact(3,(('CCZ',0,1,2),),()).status,'REJECT_COUNTEREXAMPLE')
    def test_lean_generation_no_admit(self):
        a=(('CCX',0,1,3),('CCX',0,2,3))
        b,_,_=propose(4,a);s=lean_source([(4,a,b)])
        self.assertIn('List.range 16',s);self.assertIn('by decide',s);self.assertNotIn('sorry',s)
        with self.assertRaises(ValueError):lean_source([(3,(('CX',0,0),),())])
    def test_book_reuse_and_tamper(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'rules.json';a=(('CCX',0,1,3),('CCX',0,2,3))
            book=RuleBook(p);b=book.discover(4,a);book.save();again=RuleBook(p)
            self.assertEqual(again.discover(4,a),b);self.assertEqual(again.stats['memory_hits'],1);self.assertEqual(again.stats['new_searches'],0)
            doc=json.loads(p.read_text());doc['rules'][0][2]=[];p.write_text(json.dumps(doc))
            with self.assertRaises(ValueError):RuleBook(p)
    def test_recursive_refinement_direct_certificate(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'book.json';b=(('CCX',0,1,3),('CCX',0,2,3))
            a=(('X',0),('X',0),*b)
            p.write_text(json.dumps({'schema':1,'rules':[[4,a,b]]}))
            br=RuleBook(p);r=br.refine(rounds=2);self.assertEqual(r['improved'],1)
            c=br.rules[4,a];self.assertEqual(cost(c)[0],1)
            self.assertEqual(exact(4,a,c).status,'EXACT');br.save()
            self.assertEqual(RuleBook(p).rules[4,a],c)
    def test_cross_measurement_disjoint(self):
        self.assertTrue(may_cross(('CCX',0,1,2),'HMR q9 b0\n'))
        self.assertFalse(may_cross(('CCX',0,1,2),'HMR q1 b0\n'))
    def test_global_pairs(self):
        with tempfile.TemporaryDirectory() as d:
            a,b=Path(d)/'a',Path(d)/'b'
            a.write_text('CCX q0 q1 q3\nHMR q8 b0\nPUSH_CONDITION if b0\nCZ q6 q7\nPOP_CONDITION\nCCX q0 q2 q3\n')
            r=optimize(a,b);self.assertEqual(r['stats']['costed_saved'],1)
            self.assertIn('HMR q8 b0\nPUSH_CONDITION if b0\nCZ q6 q7\nPOP_CONDITION\n',b.read_text())
    def test_guard_mutation_barrier(self):
        with tempfile.TemporaryDirectory() as d:
            a,b=Path(d)/'a',Path(d)/'b';a.write_text('CCX q0 q1 q3 if b0\nBIT_INVERT b0\nCCX q0 q2 q3 if b0\n')
            r=optimize(a,b);self.assertEqual(r['stats'],{});self.assertEqual(a.read_text(),b.read_text())
    def test_same_guard_factors(self):
        with tempfile.TemporaryDirectory() as d:
            a,b=Path(d)/'a',Path(d)/'b';a.write_text('PUSH_CONDITION if b0\nCCX q0 q1 q3\nX q8\nCCX q0 q2 q3\nPOP_CONDITION\n')
            r=optimize(a,b);self.assertEqual(r['stats']['costed_saved'],1);self.assertIn('X q8',b.read_text())
    def test_no_cross_unknown_or_touching_measurement(self):
        for barrier in ('HMR q1 b0','UNKNOWN q7'):
            with tempfile.TemporaryDirectory() as d:
                a,b=Path(d)/'a',Path(d)/'b'
                a.write_text(f'CCX q0 q1 q3\n{barrier}\nCCX q0 q1 q3\n')
                self.assertEqual(optimize(a,b)['stats'],{})
    def test_stream_and_budget(self):
        with tempfile.TemporaryDirectory() as d:
            a,b=Path(d)/'a',Path(d)/'b'
            a.write_text('CCX q0 q1 q3\nCCX q0 q2 q3\nHMR q7 b0\n')
            r=compile_stream(a,b,8,RuleBook(),budget=0)
            self.assertEqual(r['stats']['source_costed'],r['stats']['candidate_costed'])
            self.assertIn('HMR q7 b0\n',b.read_text())
            with self.assertRaises(ValueError):compile_stream(a,b,8,RuleBook())
    def test_seeded_signed_circuit_equivalence(self):
        rng=random.Random(10);gs=sx.generators(3)+(('Z',0),('CZ',0,1),('CCZ',0,1,2),('NEG',))
        for _ in range(48):
            a=tuple(rng.choice(gs) for _ in range(10));b,_,_=propose(3,a)
            self.assertEqual(exact(3,a,b).status,'EXACT');self.assertLessEqual(cost(b),cost(a))
if __name__=='__main__':unittest.main()
