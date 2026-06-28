"""Level 2 - contextual bandit policy using LinUCB."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from ..attacks.base import AttackConfig, AttackResult
from .base import AgentPolicy, ExperimentFeatures


_ARMS: list[AttackConfig] = [
    AttackConfig(backend="lll", lll_delta=0.75, num_samples=None, embedding_scale=1.0),
    AttackConfig(backend="lll", lll_delta=0.99, num_samples=None, embedding_scale=1.0),
    AttackConfig(backend="bkz", bkz_block_size=10, num_samples=None, embedding_scale=1.0),
    AttackConfig(backend="bkz", bkz_block_size=15, num_samples=None, embedding_scale=1.0),
    AttackConfig(backend="bkz", bkz_block_size=20, num_samples=None, embedding_scale=1.0),
    AttackConfig(backend="lll", lll_delta=0.99, num_samples=None, embedding_scale=2.0),
    AttackConfig(backend="bkz", bkz_block_size=10, num_samples=None, embedding_scale=2.0),
]

_SECRET_DISTRIBUTION_CODES = {
    "binary": 0.25,
    "ternary": 0.5,
    "uniform": 1.0,
}


def _context_vector(features: ExperimentFeatures) -> np.ndarray:
    recent_reward = 0.0
    if features.history:
        recent_reward = 1.0 if features.history[-1].success else -0.5

    return np.array(
        [
            features.n / 32.0,
            np.log2(features.q) / 10.0,
            features.m / 64.0,
            (features.noise_bound_estimate or 3.0) / 10.0,
            _SECRET_DISTRIBUTION_CODES.get(features.secret_distribution, 0.0),
            recent_reward,
        ],
        dtype=float,
    )


class LinUCBBanditPolicy(AgentPolicy):
    """LinUCB contextual bandit for attack-parameter selection."""

    def __init__(self, alpha: float = 1.0, model_path: str | Path | None = None) -> None:
        self._alpha = alpha
        dimension = len(
            _context_vector(
                ExperimentFeatures(
                    n=8,
                    q=97,
                    m=16,
                    noise_bound_estimate=3.0,
                    episode=0,
                    history=[],
                    secret_distribution="binary",
                )
            )
        )
        self._A = [np.eye(dimension) for _ in _ARMS]
        self._b = [np.zeros(dimension) for _ in _ARMS]
        self._arm_pulls: list[int] = [0] * len(_ARMS)
        self._last_chosen: int = 0
        if model_path is not None:
            self.load_model(model_path)

    def select_action(self, features: ExperimentFeatures) -> AttackConfig:
        context = _context_vector(features)
        unexplored_arm = self._first_unexplored_arm()
        if unexplored_arm is not None:
            return self._select_arm(unexplored_arm, features)

        ucb_scores = [self._score_arm(matrix, vector, context) for matrix, vector in zip(self._A, self._b)]
        chosen = int(np.argmax(ucb_scores))
        return self._select_arm(chosen, features)

    def update(self, features: ExperimentFeatures, result: AttackResult, reward: float) -> None:
        context = _context_vector(features)
        self._A[self._last_chosen] += np.outer(context, context)
        self._b[self._last_chosen] += reward * context

    @property
    def arm_pulls(self) -> list[int]:
        return list(self._arm_pulls)

    def save_model(self, path: str | Path) -> None:
        model_path = Path(path)
        model_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "alpha": self._alpha,
            "arms": [arm.__dict__ for arm in _ARMS],
            "A": [matrix.tolist() for matrix in self._A],
            "b": [vector.tolist() for vector in self._b],
            "arm_pulls": self._arm_pulls,
        }
        with model_path.open("w", encoding="utf-8") as file:
            json.dump(payload, file, indent=2)

    def load_model(self, path: str | Path) -> None:
        model_path = Path(path)
        with model_path.open(encoding="utf-8") as file:
            payload = json.load(file)

        self._validate_payload(payload)
        self._alpha = float(payload.get("alpha", self._alpha))
        self._A = [np.array(matrix, dtype=float) for matrix in payload["A"]]
        self._b = [np.array(vector, dtype=float) for vector in payload["b"]]
        self._arm_pulls = [int(value) for value in payload.get("arm_pulls", [0] * len(_ARMS))]

    def _first_unexplored_arm(self) -> int | None:
        for index, pulls in enumerate(self._arm_pulls):
            if pulls == 0:
                return index
        return None

    def _select_arm(self, chosen: int, features: ExperimentFeatures) -> AttackConfig:
        self._arm_pulls[chosen] += 1
        self._last_chosen = chosen

        arm = _ARMS[chosen]
        return AttackConfig(
            backend=arm.backend,
            lll_delta=arm.lll_delta,
            bkz_block_size=arm.bkz_block_size,
            num_samples=arm.num_samples or features.m,
            embedding_scale=arm.embedding_scale,
        )

    def _score_arm(self, matrix: np.ndarray, vector: np.ndarray, context: np.ndarray) -> float:
        inverse = np.linalg.inv(matrix)
        theta = inverse @ vector
        uncertainty = self._alpha * np.sqrt(context @ inverse @ context)
        return float(theta @ context) + float(uncertainty)

    def _validate_payload(self, payload: dict) -> None:
        if len(payload["A"]) != len(_ARMS) or len(payload["b"]) != len(_ARMS):
            raise ValueError("Model arm count does not match the current action space")
