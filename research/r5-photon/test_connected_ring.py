import unittest
from photon import polynomial, compositions, direct_probability, components
from connected_ring import *
class TestRing(unittest.TestCase):
    def exhaustive(self,r):
        g=polynomial(r.full_transfer(),r.inputs)
        self.assertEqual(len(components(r.full_transfer())),1)
        mass=Fraction(0)
        for q in compositions(sum(r.inputs),len(r.inputs)):
            self.assertEqual(r.coefficient(q),g.get(q,0))
            mass+=r.probability(q)
        self.assertEqual(mass,1)

    def test_connected_exhaustive(self):
        self.exhaustive(Ring((1,1)*3))
        self.exhaustive(Ring((2,0,1,1,0,1)))

    def test_non_hadamard(self):
        self.exhaustive(Ring((1,0)*3,first=((3,4),(4,-3)),second=((2,-1),(1,2))))

    def test_small_permutation_reference(self):
        r=Ring((1,1,1,0))
        for q in compositions(3,4):
            self.assertAlmostEqual(float(r.probability(q)),direct_probability(r.full_transfer(),r.inputs,q))

    def test_interference_paths(self):
        r=Ring((1,0)*3)
        cancel=[]
        constructive=[]
        for q in compositions(3,6):
            paths=r.contributions(q)
            if len(paths)>1:
                if r.coefficient(q)==0: cancel.append(q)
                elif r.coefficient(q)**2>sum(v*v for _,v in paths): constructive.append(q)
        self.assertTrue(cancel)
        self.assertTrue(constructive)

    def test_vacuum_and_bad_input(self):
        self.assertEqual(Ring((0,)*6).probability((0,)*6),1)
        with self.assertRaises(ValueError): Ring((1,0,0))
        with self.assertRaises(ValueError): Ring((1,0)*2,first=((1,1),(1,0)))
        self.assertEqual(Ring((1,0)*2).probability((0,)*4),0)
        with self.assertRaises(ValueError): Ring((1,0)*2).probability((0,-1,1,1))

if __name__=="__main__": unittest.main()
