"""Level 0 – Random policy (baseline).

Selects attack parameters uniformly at random from a fixed discrete set.
No learning, no memory of past results. Used as the baseline comparison
for all higher-level agents.
"""

import random

from ..attacks.base import AttackConfig
from .base import AgentPolicy, ExperimentFeatures


_LLL_DELTAS = [0.75, 0.99]
_BKZ_BLOCK_SIZES = [10, 15, 20]
_BACKENDS = ["lll", "bkz"]
_SAMPLE_FRACTIONS = [0.5, 0.75, 1.0]


class RandomPolicy(AgentPolicy):
    """Uniformly random parameter selection (Level 0 baseline)."""

    def __init__(self, seed: int | None = None) -> None:
        self._rng = random.Random(seed)

    def select_action(self, features: ExperimentFeatures) -> AttackConfig:
        backend = self._rng.choice(_BACKENDS)
        m_use = max(4, int(features.m * self._rng.choice(_SAMPLE_FRACTIONS)))
        return AttackConfig(
            backend=backend,
            lll_delta=self._rng.choice(_LLL_DELTAS),
            bkz_block_size=self._rng.choice(_BKZ_BLOCK_SIZES),
            num_samples=m_use,
            embedding_scale=1.0,
        )
