from .base import AttackBackend, AttackConfig, AttackResult
from .brute_force import BruteForceAttack
from .lwe_embedding import LWEEmbeddingAttack, build_embedding_lattice
from .lll_attack import LLLAttack
from .bkz_attack import BKZAttack

REGISTRY: dict[str, type[AttackBackend]] = {
    "brute_force": BruteForceAttack,
    "lwe_embedding": LWEEmbeddingAttack,
    "lll": LLLAttack,
    "bkz": BKZAttack,
}


def get_backend(name: str) -> AttackBackend:
    if name not in REGISTRY:
        raise ValueError(f"Unknown attack backend '{name}'. Available: {list(REGISTRY)}")
    return REGISTRY[name]()


__all__ = [
    "AttackBackend",
    "AttackConfig",
    "AttackResult",
    "BruteForceAttack",
    "LWEEmbeddingAttack",
    "LLLAttack",
    "BKZAttack",
    "REGISTRY",
    "get_backend",
    "build_embedding_lattice",
]
