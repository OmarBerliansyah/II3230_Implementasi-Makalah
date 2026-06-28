"""Level 1 – Rule-based policy.

Uses explicit if-then rules derived from lattice reduction theory
and LWE hardness intuition to select parameters based on observable
features. No probabilistic learning involved.

Rules follow the principle: harder instances (larger n, larger q/noise ratio)
should use stronger reduction (BKZ with larger block size) and more samples.
"""

from ..attacks.base import AttackConfig
from .base import AgentPolicy, ExperimentFeatures


class RuleBasedPolicy(AgentPolicy):
    """Deterministic expert rules for parameter selection (Level 1)."""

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
        # Use BKZ for larger or harder instances; LLL for easy ones.
        if n >= 20 or q >= 97:
            return "bkz"
        if last_success:
            # Stick with LLL if it worked recently.
            return "lll"
        return "lll" if n <= 12 else "bkz"

    def _choose_lll_delta(self, n: int, last_success: bool) -> float:
        # Higher delta = better reduction quality but slower.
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
        # More samples reduce noise but increase lattice dimension.
        if n <= 12:
            return max(n + 4, m // 2)
        return m
