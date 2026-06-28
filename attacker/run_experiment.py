"""Entry point for running experiments from the command line.

Usage examples:

  # Run 20 episodes with the rule-based policy on a local instance
  python run_experiment.py --policy rule_based --episodes 20 --n 12 --q 97 --seed 42

  # Run the bandit policy with more episodes for learning
  python run_experiment.py --policy bandit --episodes 100 --n 16 --q 97 --seed 0

  # Grid search baseline
  python run_experiment.py --policy grid --episodes 24 --n 8 --q 53 --seed 1
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from core.policies import get_policy
from core.policies.bandit_policy import LinUCBBanditPolicy
from core.runner import ExperimentRunner
from core.targets.difficulty import config_from_profile, profile_names
from core.targets.toy_lwe import LocalToyLWEAdapter, ToyLWEConfig


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run Toy-LWE cryptanalysis experiments")
    parser.add_argument("--policy", default="rule_based",
                        choices=["random", "grid", "rule_based", "bandit"],
                        help="Agent policy level")
    parser.add_argument("--profile", choices=profile_names(), default="toy_weak")
    parser.add_argument("--episodes", type=int, default=30)
    parser.add_argument("--n", type=int, default=None, help="Secret dimension")
    parser.add_argument("--q", type=int, default=None, help="Modulus")
    parser.add_argument("--m", type=int, default=None, help="Number of LWE samples")
    parser.add_argument("--noise-bound", type=int, default=None)
    parser.add_argument(
        "--secret-distribution",
        choices=["binary", "ternary", "uniform"],
        default=None,
        help="Secret distribution for local Toy-LWE instances",
    )
    parser.add_argument("--seed", type=int, default=None)
    parser.add_argument("--log-dir", type=str, default="attacker/logs")
    parser.add_argument("--model-in", type=str, default=None, help="Load a trained bandit model")
    parser.add_argument("--model-out", type=str, default=None, help="Save the bandit model after the run")
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    config = _build_config(args)

    adapter = LocalToyLWEAdapter(config)
    adapter.fetch_public_samples()

    policy_kwargs = {}
    if args.policy == "bandit" and args.model_in:
        policy_kwargs["model_path"] = args.model_in
    policy = get_policy(args.policy, **policy_kwargs)

    runner = ExperimentRunner(
        adapter=adapter,
        policy=policy,
        strategy_name=args.policy,
        log_dir=args.log_dir,
        true_secret=adapter.ground_truth_secret(),
    )

    print(
        "Running "
        f"{args.episodes} episodes | policy={args.policy} | profile={args.profile} "
        f"| n={config.n}, q={config.q}, m={config.m}"
    )
    records = runner.run(num_episodes=args.episodes, lwe_config=config)

    if args.policy == "bandit" and args.model_out:
        if not isinstance(policy, LinUCBBanditPolicy):
            raise TypeError("Expected LinUCBBanditPolicy for --model-out")
        policy.save_model(args.model_out)

    successes = sum(1 for r in records if r.success)
    total_reward = sum(r.reward for r in records)
    print(f"Done. Success rate: {successes}/{args.episodes} | Total reward: {total_reward:.2f}")
    print(f"Logs saved to: {args.log_dir}/")


def _build_config(args: argparse.Namespace) -> ToyLWEConfig:
    config = config_from_profile(args.profile, seed=args.seed)
    return ToyLWEConfig(
        n=args.n if args.n is not None else config.n,
        q=args.q if args.q is not None else config.q,
        m=args.m if args.m is not None else config.m,
        noise_bound=args.noise_bound if args.noise_bound is not None else config.noise_bound,
        secret_distribution=args.secret_distribution or config.secret_distribution,
        noise_distribution=config.noise_distribution,
        seed=args.seed,
    )


if __name__ == "__main__":
    main()
