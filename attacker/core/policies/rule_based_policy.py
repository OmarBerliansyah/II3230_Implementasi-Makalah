from ..attacks.base import AttackConfig
from .base import AgentPolicy, ExperimentFeatures


class RuleBasedPolicy(AgentPolicy):
    def select_action(self, features: ExperimentFeatures) -> AttackConfig:
        n, q, m = features.n, features.q, features.m
        last_success = any(r.success for r in features.history[-3:]) if features.history else False

        backend = self._choose_backend(n, q, last_success)
        lll_delta = self._choose_lll_delta(n, last_success)
        bkz_block_size = self._choose_bkz_block_size(n, q)
        num_samples = self._choose_sample_count(m, n, q)

        return AttackConfig(
            backend=backend,
            lll_delta=lll_delta,
            bkz_block_size=bkz_block_size,
            num_samples=num_samples,
            embedding_scale=1.0,
        )

    def _choose_backend(self, n: int, q: int, last_success: bool) -> str:
        if n >= 20 or q >= 97:
            return "bkz"
        if last_success:
            return "lll"
        return "lll" if n <= 12 else "bkz"

    def _choose_lll_delta(self, n: int, last_success: bool) -> float:
        if n <= 12 and not last_success:
            return 0.99
        return 0.75 if n >= 24 else 0.99

    def _choose_bkz_block_size(self, n: int, q: int) -> int:
        if n <= 12:
            return 10
        if n <= 20:
            return 15
        return 20

    def _choose_sample_count(self, m: int, n: int, q: int) -> int:
        if n <= 12:
            return max(n + 4, m // 2)
        return m
