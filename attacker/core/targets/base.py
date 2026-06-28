from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any


@dataclass
class LWEPublicSamples:
    """Public data exposed by the target service."""
    A: Any          # matrix of shape (m, n) mod q
    b: Any          # vector of shape (m,) mod q
    n: int          # secret dimension
    q: int          # modulus
    m: int          # number of samples


class TargetAdapter(ABC):
    """Abstraction over different LWE target configurations.

    Concrete adapters fetch public samples from the target service
    and expose them in a uniform format for attack backends.
    Adapters must not contain any agent logic.
    """

    @abstractmethod
    def fetch_public_samples(self) -> LWEPublicSamples:
        """Retrieve public (A, b) samples from the target."""

    @abstractmethod
    def verify_secret(self, secret_candidate: Any) -> bool:
        """Return True if the candidate secret matches the actual secret.

        In a real black-box setting this may be unavailable; implementations
        may rely on local ground truth for research purposes only.
        """
