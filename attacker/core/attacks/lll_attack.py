"""LLL lattice reduction attack on Toy-LWE."""

import time

import numpy as np

from ..targets.base import LWEPublicSamples
from .base import AttackBackend, AttackConfig, AttackResult
from .lwe_embedding import build_embedding_lattice


def _try_fpylll_lll(basis: np.ndarray, delta: float) -> np.ndarray | None:
    """Attempt LLL reduction via fpylll. Returns reduced basis or None."""
    try:
        from fpylll import IntegerMatrix, LLL  # type: ignore

        dim = basis.shape[0]
        matrix = IntegerMatrix(dim, dim)
        for row in range(dim):
            for col in range(dim):
                matrix[row][col] = int(basis[row, col])
        LLL.reduction(matrix, delta=delta)
        return np.array(
            [[matrix[row][col] for col in range(dim)] for row in range(dim)],
            dtype=np.int64,
        )
    except ImportError:
        return None


def _gram_schmidt_lll(basis: np.ndarray, delta: float) -> np.ndarray:
    """Pure-Python LLL for small development instances."""
    reduced = basis.astype(float).copy()
    dimension = reduced.shape[0]
    mu = np.zeros((dimension, dimension))
    orthogonal = reduced.copy()

    def gram_schmidt_coefficient(row: int, basis_row: int) -> float:
        denominator = np.dot(orthogonal[basis_row], orthogonal[basis_row])
        return float(np.dot(reduced[row], orthogonal[basis_row]) / denominator)

    def update_orthogonal(row: int) -> None:
        orthogonal[row] = reduced[row].copy()
        for basis_row in range(row):
            mu[row, basis_row] = gram_schmidt_coefficient(row, basis_row)
            orthogonal[row] -= mu[row, basis_row] * orthogonal[basis_row]

    for row in range(dimension):
        update_orthogonal(row)

    row = 1
    while row < dimension:
        for basis_row in range(row - 1, -1, -1):
            mu[row, basis_row] = gram_schmidt_coefficient(row, basis_row)
            if abs(mu[row, basis_row]) > 0.5:
                reduced[row] -= round(mu[row, basis_row]) * reduced[basis_row]
                update_orthogonal(row)

        current_norm = float(np.dot(orthogonal[row], orthogonal[row]))
        previous_norm = float(np.dot(orthogonal[row - 1], orthogonal[row - 1]))
        lovasz_bound = (delta - mu[row, row - 1] ** 2) * previous_norm
        if current_norm >= lovasz_bound:
            row += 1
            continue

        reduced[[row, row - 1]] = reduced[[row - 1, row]]
        for update_row in range(dimension):
            update_orthogonal(update_row)
        row = max(row - 1, 1)

    return reduced.astype(np.int64)


def _fold_mod_q(values: np.ndarray, q: int) -> np.ndarray:
    folded = values % q
    return np.where(folded > q // 2, folded - q, folded)


def _candidate_error(
    A: np.ndarray,
    b: np.ndarray,
    candidate: np.ndarray,
    q: int,
) -> int:
    residual = _fold_mod_q(A @ candidate - b, q)
    return int(np.max(np.abs(residual)))


def _extract_secret(
    reduced_basis: np.ndarray,
    A: np.ndarray,
    b: np.ndarray,
    q: int,
) -> np.ndarray | None:
    """Return the row-derived secret that best satisfies b = A*s + e mod q."""
    secret_size = A.shape[1]
    best_candidate: np.ndarray | None = None
    best_error: int | None = None

    for row in reduced_basis:
        row_secret = row[:secret_size].astype(np.int64)
        for candidate in (row_secret % q, (-row_secret) % q):
            error = _candidate_error(A, b, candidate, q)
            if best_error is None or error < best_error:
                best_candidate = candidate
                best_error = error

    if best_candidate is not None and best_error is not None and best_error <= q // 8:
        return best_candidate
    return None


class LLLAttack(AttackBackend):
    """LLL reduction on the Kannan embedding lattice."""

    def run(self, samples: LWEPublicSamples, config: AttackConfig) -> AttackResult:
        samples_used = config.num_samples or samples.m
        A_sub = samples.A[:samples_used]
        b_sub = samples.b[:samples_used]

        start = time.perf_counter()
        try:
            lattice = build_embedding_lattice(A_sub, b_sub, samples.q, config.embedding_scale)

            reduced = _try_fpylll_lll(lattice, config.lll_delta)
            if reduced is None:
                reduced = _gram_schmidt_lll(lattice, config.lll_delta)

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
                    backend="lll",
                )
            return AttackResult(
                success=False,
                recovered_secret=None,
                secret_distance=None,
                runtime_seconds=runtime,
                memory_bytes=lattice.nbytes,
                retries_used=0,
                backend="lll",
                error="no valid secret candidate found after LLL",
            )
        except Exception as exc:
            return AttackResult(
                success=False,
                recovered_secret=None,
                secret_distance=None,
                runtime_seconds=time.perf_counter() - start,
                memory_bytes=None,
                retries_used=0,
                backend="lll",
                error=str(exc),
            )
