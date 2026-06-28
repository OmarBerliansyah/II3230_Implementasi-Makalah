from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

import numpy as np

from ..targets.base import LWEPublicSamples


@dataclass
class AttackConfig:
    """Parameters chosen by the agent policy for a single attack run."""
    backend: str = "lll"            # "brute_force" | "lwe_embedding" | "lll" | "bkz"
    lll_delta: float = 0.99
    bkz_block_size: int = 10
    num_samples: int | None = None  # None = use all available samples
    embedding_scale: float = 1.0
    max_retries: int = 1
    timeout_seconds: float = 60.0


@dataclass
class AttackResult:
    success: bool
    recovered_secret: np.ndarray | None
    secret_distance: float | None    # L2 distance from true secret (if known)
    runtime_seconds: float
    memory_bytes: int | None
    retries_used: int
    backend: str
    error: str | None = None


class AttackBackend(ABC):
    """Executes a cryptanalysis strategy against LWE public samples.

    Attack backends are responsible for the mathematical execution only.
    They do not select parameters (that is the agent policy's job) and
    do not log results (that is the experiment runner's job).
    """

    @abstractmethod
    def run(self, samples: LWEPublicSamples, config: AttackConfig) -> AttackResult:
        """Execute the attack and return a structured result."""
