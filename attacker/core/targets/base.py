from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any


@dataclass
class LWEPublicSamples:
    A: Any
    b: Any
    n: int
    q: int
    m: int


class TargetAdapter(ABC):
    @abstractmethod
    def fetch_public_samples(self) -> LWEPublicSamples:
        ...

    @abstractmethod
    def verify_secret(self, secret_candidate: Any) -> bool:
        ...
