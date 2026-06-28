import tempfile
import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core.policies.bandit_policy import LinUCBBanditPolicy
from core.policies.base import ExperimentFeatures
from core.targets.difficulty import config_from_profile, profile_names


class DifficultyProfileTests(unittest.TestCase):
    def test_named_profiles_have_valid_lwe_shapes(self) -> None:
        for name in profile_names():
            config = config_from_profile(name, seed=1)
            self.assertGreater(config.n, 0)
            self.assertGreater(config.q, 2)
            self.assertGreaterEqual(config.m, config.n)
            self.assertIn(config.secret_distribution, {"binary", "ternary", "uniform"})


class BanditPersistenceTests(unittest.TestCase):
    def test_saved_model_can_be_loaded(self) -> None:
        features = ExperimentFeatures(
            n=8,
            q=97,
            m=16,
            noise_bound_estimate=3,
            episode=0,
            history=[],
            secret_distribution="binary",
        )
        policy = LinUCBBanditPolicy(alpha=0.5)
        first_action = policy.select_action(features)

        with tempfile.TemporaryDirectory() as temp_dir:
            model_path = Path(temp_dir) / "bandit.json"
            policy.save_model(model_path)
            loaded_policy = LinUCBBanditPolicy(model_path=model_path)
            loaded_action = loaded_policy.select_action(features)

        self.assertEqual(first_action.backend, loaded_action.backend)
        self.assertEqual(first_action.embedding_scale, loaded_action.embedding_scale)


if __name__ == "__main__":
    unittest.main()
