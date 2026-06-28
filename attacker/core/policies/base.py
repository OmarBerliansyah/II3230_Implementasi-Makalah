from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any

from ..attacks.base import AttackConfig, AttackResult
from ..targets.base import LWEPublicSamples


@dataclass
class ExperimentFeatures:
    """Observable features available to the agent policy.

    The policy must not receive ground-truth secrets or internal
    service state; only features derivable from public samples
    and prior experiment results.
    """
    n: int
    q: int
    m: int
    noise_bound_estimate: float | None  # may be unknown in black-box setting
    episode: int                        # current episode number (0-indexed)
    history: list[AttackResult]         # results from previous episodes
    secret_distribution: str = "unknown"


class AgentPolicy(ABC):
    """Selects attack configuration for the next experiment episode.

    Policies observe experiment features and return an AttackConfig.
    They must not modify the attack implementation or access target
    service internals.
    """

    @abstractmethod
    def select_action(self, features: ExperimentFeatures) -> AttackConfig:
        """Return the AttackConfig to use for the next episode."""

    def update(self, features: ExperimentFeatures, result: AttackResult, reward: float) -> None:
        """Optional feedback hook called after each episode completes.

        Stateless policies (Level 0, 1) may leave this as a no-op.
        Learning policies (Level 2) use this to update their internal model.
        """
