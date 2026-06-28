from .base import AgentPolicy, ExperimentFeatures
from .random_policy import RandomPolicy
from .grid_search_policy import GridSearchPolicy
from .rule_based_policy import RuleBasedPolicy
from .bandit_policy import LinUCBBanditPolicy

REGISTRY: dict[str, type[AgentPolicy]] = {
    "random": RandomPolicy,
    "grid": GridSearchPolicy,
    "rule_based": RuleBasedPolicy,
    "bandit": LinUCBBanditPolicy,
}


def get_policy(name: str, **kwargs) -> AgentPolicy:
    if name not in REGISTRY:
        raise ValueError(f"Unknown policy '{name}'. Available: {list(REGISTRY)}")
    return REGISTRY[name](**kwargs)


__all__ = [
    "AgentPolicy",
    "ExperimentFeatures",
    "RandomPolicy",
    "GridSearchPolicy",
    "RuleBasedPolicy",
    "LinUCBBanditPolicy",
    "REGISTRY",
    "get_policy",
]
