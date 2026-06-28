"""ExperimentRunner: orchestrates the agent-attack-evaluate loop.

Responsibilities:
- Generate or load a target LWE instance.
- Call the agent policy to select an attack configuration.
- Execute the attack backend.
- Evaluate the result and compute reward.
- Log structured metrics to CSV/JSON.

The runner does not contain any cryptographic logic or agent learning
internals; it is purely an orchestrator.
"""

from __future__ import annotations

import csv
import json
import uuid
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from ..attacks import AttackResult, get_backend
from ..policies import AgentPolicy, ExperimentFeatures
from ..targets.base import LWEPublicSamples, TargetAdapter
from ..targets.toy_lwe import ToyLWEConfig
from .evaluator import RewardContext, compute_reward, compute_secret_distance


@dataclass
class RunRecord:
    run_id: str
    strategy: str
    n: int
    m: int
    q: int
    noise_distribution: str
    noise_bound: int
    secret_distribution: str
    seed: int | None
    backend: str
    lll_delta: float
    bkz_block_size: int
    num_samples_used: int
    embedding_scale: float
    success: bool
    secret_distance: float | None
    runtime_seconds: float
    memory_bytes: int | None
    retries_used: int
    reward: float
    error: str | None
    episode: int


class ExperimentRunner:
    """Runs a sequence of episodes: target → policy → attack → evaluate → log."""

    def __init__(
        self,
        adapter: TargetAdapter,
        policy: AgentPolicy,
        strategy_name: str,
        log_dir: str | Path = "logs",
        true_secret: np.ndarray | None = None,
        update_policy: bool = True,
        save_logs: bool = True,
    ) -> None:
        self._adapter = adapter
        self._policy = policy
        self._strategy_name = strategy_name
        self._log_dir = Path(log_dir)
        self._log_dir.mkdir(parents=True, exist_ok=True)
        self._true_secret = true_secret
        self._update_policy = update_policy
        self._save_logs_enabled = save_logs
        self._history: list[AttackResult] = []

    def run(self, num_episodes: int, lwe_config: ToyLWEConfig | None = None) -> list[RunRecord]:
        records: list[RunRecord] = []
        samples = self._adapter.fetch_public_samples()

        for episode in range(num_episodes):
            features = ExperimentFeatures(
                n=samples.n,
                q=samples.q,
                m=samples.m,
                noise_bound_estimate=lwe_config.noise_bound if lwe_config else None,
                episode=episode,
                history=list(self._history[-10:]),  # sliding window
                secret_distribution=lwe_config.secret_distribution if lwe_config else "unknown",
            )

            attack_config = self._policy.select_action(features)
            backend = get_backend(attack_config.backend)
            result = backend.run(samples, attack_config)

            # Annotate distance if we have ground truth
            if (
                result.success
                and result.recovered_secret is not None
                and self._true_secret is not None
            ):
                result.secret_distance = compute_secret_distance(
                    result.recovered_secret, self._true_secret, samples.q
                )

            reward = compute_reward(
                result,
                RewardContext(true_secret=self._true_secret, q=samples.q),
            )

            if self._update_policy:
                self._policy.update(features, result, reward)
            self._history.append(result)

            record = RunRecord(
                run_id=str(uuid.uuid4())[:8],
                strategy=self._strategy_name,
                n=samples.n,
                m=samples.m,
                q=samples.q,
                noise_distribution=lwe_config.noise_distribution if lwe_config else "unknown",
                noise_bound=lwe_config.noise_bound if lwe_config else -1,
                secret_distribution=lwe_config.secret_distribution if lwe_config else "unknown",
                seed=lwe_config.seed if lwe_config else None,
                backend=result.backend,
                lll_delta=attack_config.lll_delta,
                bkz_block_size=attack_config.bkz_block_size,
                num_samples_used=attack_config.num_samples or samples.m,
                embedding_scale=attack_config.embedding_scale,
                success=result.success,
                secret_distance=result.secret_distance,
                runtime_seconds=result.runtime_seconds,
                memory_bytes=result.memory_bytes,
                retries_used=result.retries_used,
                reward=reward,
                error=result.error,
                episode=episode,
            )
            records.append(record)

        if self._save_logs_enabled:
            self._save_logs(records)
        return records

    def _save_logs(self, records: list[RunRecord]) -> None:
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
        stem = f"{self._strategy_name}_{timestamp}_{uuid.uuid4().hex[:6]}"

        csv_path = self._log_dir / f"{stem}.csv"
        json_path = self._log_dir / f"{stem}.json"

        if records:
            with csv_path.open("w", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=asdict(records[0]).keys())
                writer.writeheader()
                writer.writerows(asdict(r) for r in records)

        with json_path.open("w") as f:
            json.dump([asdict(r) for r in records], f, indent=2)
