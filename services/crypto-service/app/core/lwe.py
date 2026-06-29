from __future__ import annotations

from dataclasses import dataclass
import hashlib
import hmac

import numpy as np


DEFAULT_N = 8
DEFAULT_Q = 97
DEFAULT_M = 16
DEFAULT_NOISE_BOUND = 3
DEFAULT_SECRET_DISTRIBUTION = "binary"


@dataclass(frozen=True)
class LWEParameterSet:
    n: int
    q: int
    m: int
    noise_bound: int
    secret_distribution: str
    seed: int | None = None

    def to_public_dict(self) -> dict:
        return {
            "n": self.n,
            "q": self.q,
            "m": self.m,
            "noise_bound": self.noise_bound,
            "secret_distribution": self.secret_distribution,
            "seed": self.seed,
        }


def generate_params(
    n: int = DEFAULT_N,
    q: int = DEFAULT_Q,
    m: int = DEFAULT_M,
    noise_bound: int = DEFAULT_NOISE_BOUND,
    secret_distribution: str = DEFAULT_SECRET_DISTRIBUTION,
    seed: int | None = None,
) -> dict:
    params = LWEParameterSet(
        n=n,
        q=q,
        m=m,
        noise_bound=noise_bound,
        secret_distribution=secret_distribution,
        seed=seed,
    )
    return params.to_public_dict()


def _generate_secret(rng: np.random.Generator, n: int, q: int, distribution: str) -> np.ndarray:
    if distribution == "binary":
        return rng.integers(0, 2, size=n)
    if distribution == "ternary":
        return rng.integers(-1, 2, size=n) % q
    if distribution == "uniform":
        return rng.integers(0, q, size=n)
    raise ValueError(f"Unknown secret distribution: {distribution}")


def generate_keypair(params: dict, seed: int | None = None) -> dict:
    n, q, m, noise_bound = params["n"], params["q"], params["m"], params["noise_bound"]
    secret_distribution = params.get("secret_distribution", DEFAULT_SECRET_DISTRIBUTION)
    rng = np.random.default_rng(seed)

    A = rng.integers(0, q, size=(m, n))
    s = _generate_secret(rng, n, q, secret_distribution)
    e = rng.integers(-noise_bound, noise_bound + 1, size=m)
    b = (A @ s + e) % q

    return {
        "A": A.tolist(),
        "b": b.tolist(),
        "s": s.tolist(),
    }


def verify_response(
    b_server: list[int],
    b_client: list[int],
    q: int,
    noise_bound: int,
) -> bool:
    diff = (np.array(b_client, dtype=np.int64) - np.array(b_server, dtype=np.int64)) % q
    diff = np.where(diff > q // 2, diff - q, diff)
    return bool(np.max(np.abs(diff)) <= noise_bound * 2)


def hkdf_derive_key(
    shared_material: bytes,
    salt: bytes | None = None,
    info: bytes = b"toy-lwe-session-key",
    length: int = 32,
) -> bytes:
    if salt is None:
        salt = bytes(32)

    prk = hmac.new(salt, shared_material, hashlib.sha256).digest()

    output = b""
    previous = b""
    counter = 1
    while len(output) < length:
        previous = hmac.new(prk, previous + info + bytes([counter]), hashlib.sha256).digest()
        output += previous
        counter += 1

    return output[:length]
