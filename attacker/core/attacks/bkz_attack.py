"""BKZ lattice reduction attack on Toy-LWE.

BKZ is a stronger (and more expensive) reduction than LLL. Effective
block sizes for Toy-LWE experiments are typically 10–30; larger block
sizes increase runtime exponentially.
"""

import time

import numpy as np

from ..targets.base import LWEPublicSamples
from .base import AttackBackend, AttackConfig, AttackResult
from .lwe_embedding import build_embedding_lattice
from .lll_attack import _extract_secret


def _try_fpylll_bkz(basis: np.ndarray, block_size: int) -> np.ndarray | None:
    """Attempt BKZ reduction via fpylll. Returns reduced basis or None."""
    try:
        from fpylll import BKZ, IntegerMatrix  # type: ignore
        from fpylll.algorithms.bkz2 import BKZReduction  # type: ignore

        dim = basis.shape[0]
        M = IntegerMatrix(dim, dim)
        for i in range(dim):
            for j in range(dim):
                M[i][j] = int(basis[i, j])

        params = BKZ.Param(block_size=block_size)
        BKZReduction(M)(params)

        result = np.array([[M[i][j] for j in range(dim)] for i in range(dim)], dtype=np.int64)
        return result
    except ImportError:
        return None


class BKZAttack(AttackBackend):
    """BKZ reduction on the Kannan embedding lattice.

    Falls back to LLL when fpylll is unavailable.
    """

    def run(self, samples: LWEPublicSamples, config: AttackConfig) -> AttackResult:
        m_use = config.num_samples or samples.m
        A_sub = samples.A[:m_use]
        b_sub = samples.b[:m_use]

        start = time.perf_counter()
        try:
            lattice = build_embedding_lattice(A_sub, b_sub, samples.q, config.embedding_scale)

            reduced = _try_fpylll_bkz(lattice, config.bkz_block_size)
            backend_used = "bkz"

            if reduced is None:
                # Fallback to pure-Python LLL (slow, for development only)
                from .lll_attack import _gram_schmidt_lll
                reduced = _gram_schmidt_lll(lattice, config.lll_delta)
                backend_used = "lll_fallback"

            secret_candidate = _extract_secret(reduced, A_sub, b_sub, samples.q)
            runtime = time.perf_counter() - start

            if secret_candidate is not None:
                return AttackResult(
                    success=True,
                    recovered_secret=secret_candidate,
                    secret_distance=None,
                    runtime_seconds=runtime,
                    memory_bytes=lattice.nbytes,
                    retries_used=0,
                    backend=backend_used,
                )
            return AttackResult(
                success=False,
                recovered_secret=None,
                secret_distance=None,
                runtime_seconds=runtime,
                memory_bytes=lattice.nbytes,
                retries_used=0,
                backend=backend_used,
                error="no valid secret candidate found after BKZ",
            )
        except Exception as exc:
            return AttackResult(
                success=False,
                recovered_secret=None,
                secret_distance=None,
                runtime_seconds=time.perf_counter() - start,
                memory_bytes=None,
                retries_used=0,
                backend="bkz",
                error=str(exc),
            )
