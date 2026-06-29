from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

import numpy as np

from ..targets.base import LWEPublicSamples


@dataclass
class AttackConfig:
    backend: str = "lll"
    lll_delta: float = 0.99
    bkz_block_size: int = 10
    num_samples: int | None = None
    embedding_scale: float = 1.0
    max_retries: int = 1
    timeout_seconds: float = 60.0


@dataclass
class AttackResult:
    success: bool
    recovered_secret: np.ndarray | None
    secret_distance: float | None
    runtime_seconds: float
    memory_bytes: int | None
    retries_used: int
    backend: str
    error: str | None = None


class AttackBackend(ABC):
    @abstractmethod
    def run(self, samples: LWEPublicSamples, config: AttackConfig) -> AttackResult:
        ...
