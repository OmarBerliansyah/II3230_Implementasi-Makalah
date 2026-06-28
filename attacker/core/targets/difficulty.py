"""Named Toy-LWE difficulty profiles for reproducible experiments."""

from __future__ import annotations

from dataclasses import dataclass

from .toy_lwe import ToyLWEConfig


@dataclass(frozen=True)
class DifficultyProfile:
    name: str
    description: str
    config: ToyLWEConfig


DIFFICULTY_PROFILES: dict[str, DifficultyProfile] = {
    "toy_weak": DifficultyProfile(
        name="toy_weak",
        description="Fast sanity-check profile with visible LLL/BKZ successes.",
        config=ToyLWEConfig(n=8, q=97, m=16, noise_bound=3, secret_distribution="binary"),
    ),
    "toy_medium": DifficultyProfile(
        name="toy_medium",
        description="Learning profile with higher dimension and modulus.",
        config=ToyLWEConfig(n=12, q=257, m=28, noise_bound=3, secret_distribution="binary"),
    ),
    "toy_hard": DifficultyProfile(
        name="toy_hard",
        description="Stress profile for failure analysis and runtime trade-offs.",
        config=ToyLWEConfig(n=16, q=769, m=40, noise_bound=4, secret_distribution="ternary"),
    ),
    "toy_harder_binary": DifficultyProfile(
        name="toy_harder_binary",
        description="Phase-transition probe: larger binary-secret instance with fewer samples per dimension.",
        config=ToyLWEConfig(n=18, q=769, m=32, noise_bound=4, secret_distribution="binary"),
    ),
    "toy_harder_ternary": DifficultyProfile(
        name="toy_harder_ternary",
        description="Phase-transition probe: larger ternary-secret instance with slightly higher noise.",
        config=ToyLWEConfig(n=18, q=769, m=32, noise_bound=5, secret_distribution="ternary"),
    ),
    "toy_harder_uniform": DifficultyProfile(
        name="toy_harder_uniform",
        description="Phase-transition probe: moderate dimension with uniform secret distribution.",
        config=ToyLWEConfig(n=10, q=257, m=24, noise_bound=3, secret_distribution="uniform"),
    ),
    "uniform_probe": DifficultyProfile(
        name="uniform_probe",
        description="Small dimension but uniform secret, used as a hard contrast case.",
        config=ToyLWEConfig(n=8, q=97, m=20, noise_bound=3, secret_distribution="uniform"),
    ),
}


def profile_names() -> list[str]:
    return list(DIFFICULTY_PROFILES)


def get_difficulty_profile(name: str) -> DifficultyProfile:
    try:
        return DIFFICULTY_PROFILES[name]
    except KeyError as exc:
        available = ", ".join(profile_names())
        raise ValueError(f"Unknown difficulty profile '{name}'. Available: {available}") from exc


def config_from_profile(name: str, seed: int | None = None) -> ToyLWEConfig:
    profile = get_difficulty_profile(name)
    config = profile.config
    return ToyLWEConfig(
        n=config.n,
        q=config.q,
        m=config.m,
        noise_bound=config.noise_bound,
        secret_distribution=config.secret_distribution,
        noise_distribution=config.noise_distribution,
        seed=seed,
    )
