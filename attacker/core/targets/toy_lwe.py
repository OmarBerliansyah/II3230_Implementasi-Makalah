"""Toy-LWE target adapter.

Fetches public samples either from a live crypto-service endpoint
or generates a deterministic local instance for offline experiments.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np

from .base import LWEPublicSamples, TargetAdapter


@dataclass
class ToyLWEConfig:
    n: int = 8
    q: int = 97
    m: int = 16
    noise_bound: int = 3
    secret_distribution: str = "binary"
    noise_distribution: str = "bounded_uniform"
    seed: int | None = None


@dataclass
class ToyLWEInstance:
    A: np.ndarray
    b: np.ndarray
    s: np.ndarray   # ground-truth secret (only available locally)
    e: np.ndarray   # noise vector (only available locally)
    config: ToyLWEConfig


def generate_toy_lwe(config: ToyLWEConfig) -> ToyLWEInstance:
    """Generate a deterministic Toy-LWE instance from config.

    b = A*s + e  (mod q)

    All arithmetic is mod q. The secret and noise distributions are
    parameterised by config; this function does not apply any error
    correction or encoding beyond the plain LWE relation.
    """
    rng = np.random.default_rng(config.seed)

    A = rng.integers(0, config.q, size=(config.m, config.n))

    if config.secret_distribution == "binary":
        s = rng.integers(0, 2, size=config.n)
    elif config.secret_distribution == "ternary":
        s = rng.integers(-1, 2, size=config.n) % config.q
    elif config.secret_distribution == "uniform":
        s = rng.integers(0, config.q, size=config.n)
    else:
        raise ValueError(f"Unknown secret distribution: {config.secret_distribution}")

    if config.noise_distribution != "bounded_uniform":
        raise ValueError(f"Unknown noise distribution: {config.noise_distribution}")
    e = rng.integers(-config.noise_bound, config.noise_bound + 1, size=config.m)

    b = (A @ s + e) % config.q

    return ToyLWEInstance(A=A, b=b, s=s, e=e, config=config)


class LocalToyLWEAdapter(TargetAdapter):
    """Generates and holds a local Toy-LWE instance (offline mode).

    Useful for experiment runner when no live service is available.
    """

    def __init__(self, config: ToyLWEConfig) -> None:
        self._config = config
        self._instance: ToyLWEInstance | None = None

    def fetch_public_samples(self) -> LWEPublicSamples:
        if self._instance is None:
            self._instance = generate_toy_lwe(self._config)
        inst = self._instance
        return LWEPublicSamples(
            A=inst.A,
            b=inst.b,
            n=inst.config.n,
            q=inst.config.q,
            m=inst.config.m,
        )

    def ground_truth_secret(self) -> np.ndarray:
        """Return the true secret vector for evaluation purposes.

        Only available for local instances where the secret is known.
        Must be called after fetch_public_samples().
        """
        if self._instance is None:
            raise RuntimeError("fetch_public_samples must be called first")
        return self._instance.s.copy()

    def verify_secret(self, secret_candidate: Any) -> bool:
        if self._instance is None:
            raise RuntimeError("fetch_public_samples must be called first")
        candidate = np.asarray(secret_candidate) % self._instance.config.q
        return bool(np.array_equal(candidate, self._instance.s % self._instance.config.q))


class RemoteToyLWEAdapter(TargetAdapter):
    """Fetches public samples from a live crypto-service via HTTP.

    The adapter only uses the public API; it never reads internal
    service state or the database directly.
    """

    def __init__(self, base_url: str, session_id: str) -> None:
        self._base_url = base_url.rstrip("/")
        self._session_id = session_id
        self._cached: LWEPublicSamples | None = None

    def fetch_public_samples(self) -> LWEPublicSamples:
        import httpx

        url = f"{self._base_url}/api/crypto/params"
        resp = httpx.get(url, params={"session_id": self._session_id}, timeout=10)
        resp.raise_for_status()
        data = resp.json()

        self._cached = LWEPublicSamples(
            A=np.array(data["A"]),
            b=np.array(data["b"]),
            n=data["n"],
            q=data["q"],
            m=data["m"],
        )
        return self._cached

    def verify_secret(self, secret_candidate: Any) -> bool:
        # Black-box setting: no ground truth available remotely.
        # We can only verify indirectly via the handshake endpoint.
        raise NotImplementedError(
            "Secret verification is not available in remote mode. "
            "Use the handshake/verify endpoint or compare encrypted payloads."
        )
