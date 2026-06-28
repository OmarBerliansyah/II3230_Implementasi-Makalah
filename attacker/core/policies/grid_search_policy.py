"""Level 0 – Grid search policy (baseline variant).

Iterates through a fixed grid of parameter combinations in a round-robin
fashion. Exhaustive and predictable; useful for parameter sweep experiments.
"""

from itertools import product

from ..attacks.base import AttackConfig
from .base import AgentPolicy, ExperimentFeatures


class GridSearchPolicy(AgentPolicy):
    """Cycles through a Cartesian product of parameter values (Level 0)."""

    def __init__(self) -> None:
        self._grid = list(
            product(
                ["lll", "bkz"],         # backend
                [0.75, 0.99],           # lll_delta
                [10, 15, 20],           # bkz_block_size
                [0.5, 0.75, 1.0],       # sample fraction
            )
        )
        self._index = 0

    def select_action(self, features: ExperimentFeatures) -> AttackConfig:
        backend, delta, block_size, frac = self._grid[self._index % len(self._grid)]
        self._index += 1
        m_use = max(4, int(features.m * frac))
        return AttackConfig(
            backend=backend,
            lll_delta=delta,
            bkz_block_size=block_size,
            num_samples=m_use,
            embedding_scale=1.0,
        )
