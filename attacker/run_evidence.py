"""Run paper-oriented Toy-LWE evidence experiments."""

from __future__ import annotations

import argparse
import csv
import json
import statistics
import sys
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from core.policies import AgentPolicy, get_policy
from core.policies.bandit_policy import LinUCBBanditPolicy
from core.runner import ExperimentRunner, RunRecord
from core.targets.difficulty import config_from_profile, profile_names
from core.targets.toy_lwe import LocalToyLWEAdapter, ToyLWEConfig


DEFAULT_PROFILES = ["toy_weak", "toy_medium", "toy_hard", "uniform_probe"]
DEFAULT_POLICIES = ["grid", "rule_based", "bandit"]
DEFAULT_TRAIN_PROFILES = ["toy_weak", "toy_medium"]


@dataclass(frozen=True)
class EvidenceSettings:
    profiles: list[str]
    policies: list[str]
    seeds: int
    seed_start: int
    train_profiles: list[str]
    train_seeds: int
    train_seed_start: int
    model_path: Path
    log_dir: Path


@dataclass(frozen=True)
class EvidenceBundle:
    records: list[dict]
    summary: list[dict]
    csv_path: Path
    json_path: Path
    summary_path: Path


@dataclass(frozen=True)
class SingleRunRequest:
    config: ToyLWEConfig
    policy: AgentPolicy
    strategy_name: str
    settings: EvidenceSettings
    update_policy: bool


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run reproducible evidence experiments for the paper")
    parser.add_argument("--profiles", default=",".join(DEFAULT_PROFILES))
    parser.add_argument("--policies", default=",".join(DEFAULT_POLICIES))
    parser.add_argument("--seeds", type=int, default=50)
    parser.add_argument("--seed-start", type=int, default=1000)
    parser.add_argument("--train-profiles", default=",".join(DEFAULT_TRAIN_PROFILES))
    parser.add_argument("--train-seeds", type=int, default=30)
    parser.add_argument("--train-seed-start", type=int, default=0)
    parser.add_argument("--model-path", default="attacker/models/bandit_policy.json")
    parser.add_argument("--log-dir", default="attacker/logs")
    parser.add_argument("--skip-training", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    settings = _settings_from_args(args)

    if not args.skip_training:
        _train_bandit(settings)

    bundle = _run_evaluation(settings)
    print(f"Evidence records: {len(bundle.records)}")
    print(f"CSV: {bundle.csv_path}")
    print(f"JSON: {bundle.json_path}")
    print(f"Summary: {bundle.summary_path}")


def _settings_from_args(args: argparse.Namespace) -> EvidenceSettings:
    profiles = _parse_names(args.profiles, profile_names(), "profile")
    train_profiles = _parse_names(args.train_profiles, profile_names(), "train profile")
    policies = _parse_names(args.policies, ["random", "grid", "rule_based", "bandit"], "policy")
    return EvidenceSettings(
        profiles=profiles,
        policies=policies,
        seeds=args.seeds,
        seed_start=args.seed_start,
        train_profiles=train_profiles,
        train_seeds=args.train_seeds,
        train_seed_start=args.train_seed_start,
        model_path=Path(args.model_path),
        log_dir=Path(args.log_dir),
    )


def _parse_names(raw_names: str, allowed_names: list[str], label: str) -> list[str]:
    names = [name.strip() for name in raw_names.split(",") if name.strip()]
    unknown = [name for name in names if name not in allowed_names]
    if unknown:
        allowed = ", ".join(allowed_names)
        raise ValueError(f"Unknown {label}(s): {unknown}. Available: {allowed}")
    return names


def _train_bandit(settings: EvidenceSettings) -> None:
    policy = LinUCBBanditPolicy()
    for profile_name in settings.train_profiles:
        for offset in range(settings.train_seeds):
            seed = settings.train_seed_start + offset
            config = config_from_profile(profile_name, seed=seed)
            _run_single(
                SingleRunRequest(
                    config=config,
                    policy=policy,
                    strategy_name=f"bandit_train_{profile_name}",
                    settings=settings,
                    update_policy=True,
                )
            )

    policy.save_model(settings.model_path)
    print(f"Trained bandit model saved to: {settings.model_path}")
    print(f"Training arm pulls: {policy.arm_pulls}")


def _run_evaluation(settings: EvidenceSettings) -> EvidenceBundle:
    records: list[dict] = []
    policies = _build_policy_instances(settings)

    for profile_name in settings.profiles:
        for policy_name in settings.policies:
            policy = policies[policy_name]
            for offset in range(settings.seeds):
                seed = settings.seed_start + offset
                config = config_from_profile(profile_name, seed=seed)
                record = _run_single(
                    SingleRunRequest(
                        config=config,
                        policy=policy,
                        strategy_name=policy_name,
                        settings=settings,
                        update_policy=False,
                    )
                )
                records.append(_with_profile(record, profile_name))
                _print_progress(records, settings)

    return _write_evidence(records, settings)


def _build_policy_instances(settings: EvidenceSettings) -> dict[str, AgentPolicy]:
    policies: dict[str, AgentPolicy] = {}
    for policy_name in settings.policies:
        if policy_name == "bandit":
            policies[policy_name] = LinUCBBanditPolicy(model_path=settings.model_path)
        else:
            policies[policy_name] = get_policy(policy_name)
    return policies


def _run_single(request: SingleRunRequest) -> RunRecord:
    adapter = LocalToyLWEAdapter(request.config)
    adapter.fetch_public_samples()
    runner = ExperimentRunner(
        adapter=adapter,
        policy=request.policy,
        strategy_name=request.strategy_name,
        log_dir=request.settings.log_dir,
        true_secret=adapter.ground_truth_secret(),
        update_policy=request.update_policy,
        save_logs=False,
    )
    return runner.run(num_episodes=1, lwe_config=request.config)[0]


def _with_profile(record: RunRecord, profile_name: str) -> dict:
    payload = asdict(record)
    payload["profile"] = profile_name
    return payload


def _print_progress(records: list[dict], settings: EvidenceSettings) -> None:
    total = len(settings.profiles) * len(settings.policies) * settings.seeds
    if len(records) == 1 or len(records) % 25 == 0 or len(records) == total:
        print(f"Evidence progress: {len(records)}/{total}")


def _write_evidence(records: list[dict], settings: EvidenceSettings) -> EvidenceBundle:
    settings.log_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    stem = f"evidence_{timestamp}_{len(records)}runs"
    csv_path = settings.log_dir / f"{stem}.csv"
    json_path = settings.log_dir / f"{stem}.json"
    summary_path = settings.log_dir / f"{stem}_summary.json"
    summary = _summarize(records)

    with csv_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=records[0].keys())
        writer.writeheader()
        writer.writerows(records)

    with json_path.open("w", encoding="utf-8") as file:
        json.dump(records, file, indent=2)

    with summary_path.open("w", encoding="utf-8") as file:
        json.dump(summary, file, indent=2)

    return EvidenceBundle(records, summary, csv_path, json_path, summary_path)


def _summarize(records: list[dict]) -> list[dict]:
    groups: dict[tuple[str, str], list[dict]] = {}
    for record in records:
        key = (str(record["profile"]), str(record["strategy"]))
        groups.setdefault(key, []).append(record)

    summary = []
    for (profile, strategy), group in sorted(groups.items()):
        runtimes = [float(record["runtime_seconds"]) for record in group]
        summary.append(
            {
                "profile": profile,
                "strategy": strategy,
                "runs": len(group),
                "success_rate": round(sum(bool(record["success"]) for record in group) / len(group), 4),
                "median_runtime_seconds": round(statistics.median(runtimes), 6),
                "p95_runtime_seconds": round(_percentile(runtimes, 0.95), 6),
                "mean_reward": round(statistics.fmean(float(record["reward"]) for record in group), 4),
            }
        )
    return summary


def _percentile(values: list[float], percentile: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    index = min(len(ordered) - 1, round((len(ordered) - 1) * percentile))
    return ordered[index]


if __name__ == "__main__":
    main()
