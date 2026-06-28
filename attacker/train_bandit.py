"""Train the Level 2 LinUCB policy across Toy-LWE difficulty profiles."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from core.policies.bandit_policy import LinUCBBanditPolicy
from core.runner import ExperimentRunner
from core.targets.difficulty import config_from_profile, profile_names
from core.targets.toy_lwe import LocalToyLWEAdapter, ToyLWEConfig


DEFAULT_PROFILES = ["toy_weak", "toy_medium"]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Train the Toy-LWE LinUCB policy")
    parser.add_argument("--profiles", default=",".join(DEFAULT_PROFILES))
    parser.add_argument("--episodes-per-profile", type=int, default=6)
    parser.add_argument("--cycles", type=int, default=2)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--alpha", type=float, default=1.0)
    parser.add_argument("--model-out", default="attacker/models/bandit_policy.json")
    parser.add_argument("--log-dir", default="attacker/logs")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    selected_profiles = _parse_profiles(args.profiles)
    policy = LinUCBBanditPolicy(alpha=args.alpha)
    records_count = 0

    for cycle in range(args.cycles):
        for index, profile_name in enumerate(selected_profiles):
            seed = args.seed + cycle * len(selected_profiles) + index
            config = config_from_profile(profile_name, seed=seed)
            records_count += _run_training_block(policy, profile_name, config, args)

    policy.save_model(args.model_out)
    print(f"Trained records: {records_count}")
    print(f"Arm pulls: {policy.arm_pulls}")
    print(f"Model saved to: {args.model_out}")


def _parse_profiles(raw_profiles: str) -> list[str]:
    selected_profiles = [profile.strip() for profile in raw_profiles.split(",") if profile.strip()]
    unknown_profiles = [profile for profile in selected_profiles if profile not in profile_names()]
    if unknown_profiles:
        available = ", ".join(profile_names())
        raise ValueError(f"Unknown profile(s): {unknown_profiles}. Available: {available}")
    return selected_profiles


def _run_training_block(
    policy: LinUCBBanditPolicy,
    profile_name: str,
    config: ToyLWEConfig,
    args: argparse.Namespace,
) -> int:
    adapter = LocalToyLWEAdapter(config)
    adapter.fetch_public_samples()
    runner = ExperimentRunner(
        adapter=adapter,
        policy=policy,
        strategy_name=f"bandit_train_{profile_name}",
        log_dir=args.log_dir,
        true_secret=adapter.ground_truth_secret(),
    )
    records = runner.run(num_episodes=args.episodes_per_profile, lwe_config=config)
    successes = sum(1 for record in records if record.success)
    print(f"{profile_name}: {successes}/{len(records)} successes, seed={config.seed}")
    return len(records)


if __name__ == "__main__":
    main()
