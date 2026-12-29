import itertools
import unittest
from axiom_loop.research.axiom_r41_reciprocal_retirement import *


class ReciprocalRetirementTests(unittest.TestCase):
    def test_small_field_all_measurement_branches(self):
        for t,a,b,m,n,r,s in itertools.product(range(1,4), *[range(4)]*6):
            self.assertEqual(baseline(t,(a,b),(m,n),r,2,7),
                             retired(t,(a,b),(m,n),r,s,2,7))

    def test_actual_field_full_basis(self):
        result = audit()
        self.assertEqual(result['basis_value_mask_checks'],4095*144)
        self.assertEqual((result['baseline_peak_helpers'],result['candidate_peak_helpers']),(24,22))
        self.assertFalse(result['full_decoder_verified'])

    def test_zero_rejected(self):
        with self.assertRaises(ValueError):
            retired(0,(1,),(1,),1,1)

    def test_source_adapter_dependency_order(self):
        events=[]
        class Builder:
            def free(self,mask): events.append(('free',mask))
        b=Builder()
        words=[tuple(range(24+12*i,36+12*i)) for i in range(4)]
        u,t=tuple(range(12)),tuple(range(12,24))
        def measure(b,w): events.append(('measure',w)); return 'u-mask'
        def phase(b,t,m): events.append(('phase',t,m))
        def scale(b,w,t): events.append(('scale',w,t)); return w[0]
        def recover(b,t): events.append(('recover',t)); return u
        def repair(b,w,u,m): events.append(('repair',w,u,m))
        emit_retired_scale_block(b,u,t,words,hmr_word=measure,phase_inverse=phase,
            deferred_scale=scale,repay=repair,compact_inverse=recover)
        self.assertEqual([x[0] for x in events], ['measure','phase','free']+['scale']*4+
                         ['recover']+['repair']*4+['measure','phase','free'])
        with self.assertRaises(ValueError):
            emit_retired_scale_block(b,u,t,[u],hmr_word=measure,phase_inverse=phase,
                deferred_scale=scale,repay=repair,compact_inverse=recover)

if __name__ == '__main__':
    unittest.main()
