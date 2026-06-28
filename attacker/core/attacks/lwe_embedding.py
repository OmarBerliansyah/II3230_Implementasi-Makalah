"""LWE embedding attack (Kannan embedding).

Embeds the LWE problem into a higher-dimensional lattice so that
the secret vector becomes a short vector, then applies lattice
reduction (LLL/BKZ) to recover it.

This module constructs the embedding lattice only. Reduction is
delegated to LLLAttack or BKZAttack so that the lattice construction
logic stays separate from the reduction algorithm.
"""

import time

import numpy as np

from ..targets.base import LWEPublicSamples
from .base import AttackBackend, AttackConfig, AttackResult


def build_embedding_lattice(
    A: np.ndarray,
    b: np.ndarray,
    q: int,
    scale: float = 1.0,
) -> np.ndarray:
    """Build the Kannan embedding lattice for LWE.

    The row basis has the form:
        [ I   A^T   0 ]
        [ 0   q*I   0 ]
        [ 0   b^T  scale]

    Combining the final row with the rows selected by the secret gives a
    short vector proportional to (-s, e, scale), where b = A*s + e mod q.

    Returns a 2D integer numpy array representing the basis matrix.
    """
    m, n = A.shape
    dim = n + m + 1

    L = np.zeros((dim, dim), dtype=np.int64)

    L[:n, :n] = np.eye(n, dtype=np.int64)
    L[:n, n : n + m] = A.T

    L[n : n + m, n : n + m] = q * np.eye(m, dtype=np.int64)
    L[n + m, n : n + m] = b
    L[n + m, n + m] = int(scale)

    return L


class LWEEmbeddingAttack(AttackBackend):
    """Constructs the embedding lattice and reports the matrix.

    Actual reduction must be triggered by wrapping this with
    LLLAttack or BKZAttack. Standalone, this class is used to
    verify lattice construction logic in unit tests.
    """

    def run(self, samples: LWEPublicSamples, config: AttackConfig) -> AttackResult:
        m_use = config.num_samples or samples.m
        A_sub = samples.A[:m_use]
        b_sub = samples.b[:m_use]

        start = time.perf_counter()
        try:
            lattice = build_embedding_lattice(
                A_sub, b_sub, samples.q, scale=config.embedding_scale
            )
            runtime = time.perf_counter() - start
            return AttackResult(
                success=False,
                recovered_secret=None,
                secret_distance=None,
                runtime_seconds=runtime,
                memory_bytes=lattice.nbytes,
                retries_used=0,
                backend="lwe_embedding",
                error="lattice built; run LLL/BKZ to reduce",
            )
        except Exception as exc:
            return AttackResult(
                success=False,
                recovered_secret=None,
                secret_distance=None,
                runtime_seconds=time.perf_counter() - start,
                memory_bytes=None,
                retries_used=0,
                backend="lwe_embedding",
                error=str(exc),
            )
