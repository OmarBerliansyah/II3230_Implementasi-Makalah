from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any

from ..attacks.base import AttackConfig, AttackResult
from ..targets.base import LWEPublicSamples


@dataclass
class ExperimentFeatures:
    n: int
    q: int
    m: int
    noise_bound_estimate: float | None
    episode: int
    history: list[AttackResult]
    secret_distribution: str = "unknown"


class AgentPolicy(ABC):
    @abstractmethod
    def select_action(self, features: ExperimentFeatures) -> AttackConfig:
        ...

    def update(self, features: ExperimentFeatures, result: AttackResult, reward: float) -> None:
        ...
