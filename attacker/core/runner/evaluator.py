"""Reward computation and secret distance evaluation."""

from dataclasses import dataclass

import numpy as np

from ..attacks.base import AttackResult


@dataclass(frozen=True)
class RewardWeights:
    success_bonus: float = 10.0
    runtime_penalty_scale: float = 0.1
    memory_penalty_scale: float = 1e-7
    retry_penalty: float = 0.5
    timeout_penalty: float = 5.0


@dataclass(frozen=True)
class RewardContext:
    true_secret: np.ndarray | None = None
    q: int | None = None
    weights: RewardWeights = RewardWeights()


def compute_secret_distance(
    recovered: np.ndarray,
    true_secret: np.ndarray,
    q: int,
) -> float:
    """Compute L2 distance between recovered and true secret mod q.

    Treats each component as a residue in [-q/2, q/2) to account for
    modular arithmetic wrap-around.
    """
    diff = (recovered.astype(int) - true_secret.astype(int)) % q
    # Fold into [-q/2, q/2)
    diff = np.where(diff > q // 2, diff - q, diff)
    return float(np.linalg.norm(diff))


def compute_reward(
    result: AttackResult,
    context: RewardContext | None = None,
) -> float:
    """Compute scalar reward for a single attack episode.

    reward = success_bonus
             - runtime_penalty_scale * runtime_seconds
             - memory_penalty_scale * memory_bytes
             - retry_penalty * retries_used
             [- timeout_penalty if result.error contains 'timeout']
    """
    context = context or RewardContext()
    weights = context.weights
    reward = 0.0

    if result.success:
        reward += weights.success_bonus
        if (
            context.true_secret is not None
            and result.recovered_secret is not None
            and context.q is not None
        ):
            dist = compute_secret_distance(
                result.recovered_secret,
                context.true_secret,
                context.q,
            )
            reward += max(0.0, 1.0 - dist / (context.q * len(context.true_secret)))
    else:
        if result.error and "timeout" in result.error.lower():
            reward -= weights.timeout_penalty

    reward -= weights.runtime_penalty_scale * result.runtime_seconds

    if result.memory_bytes is not None:
        reward -= weights.memory_penalty_scale * result.memory_bytes

    reward -= weights.retry_penalty * result.retries_used

    return round(reward, 4)
