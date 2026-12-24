import unittest
import numpy as np
from axiom_loop.investigation.query_value import fit_latent, rich_features
from axiom_loop.investigation.predictive_queries import observation
from axiom_loop.research.verify import execute


class HardQueryPolicyTests(unittest.TestCase):
    def test_rich_features_disagreement_and_latent_deploy(self):
        # 4 programs use op 12 (pos), 4 do not -> maximal disagreement 4 * 0.5 * 0.5 = 1.0.
        beam = [(12, 0), (12, 1), (12, 2), (12, 3), (0, 1), (1, 2), (2, 3), (3, 4)]
        qs = [[1, 2, 3, 4, 1, 2], [-1, -2, -3, -4, -1, -2], [-2, -1, 1, 2, -2, 1]]
        x = rich_features(beam, qs)
        self.assertEqual(x.shape, (3, 26 * 49))
        self.assertTrue(np.isfinite(x).all())
        rng = np.random.default_rng(77)
        xb = rng.normal(size=(24, 3, 26 * 49))
        obs = rng.normal(size=(24, 3, 6))
        rew = obs[:, :, 0]
        pol = fit_latent(xb, obs, rew, rank=3, reg=20.0, feature_fn=rich_features).deploy()
        idx = pol.choose(beam, qs)
        self.assertIn(idx, (0, 1, 2))
