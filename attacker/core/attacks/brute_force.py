import time
from itertools import product

import numpy as np

from ..targets.base import LWEPublicSamples
from .base import AttackBackend, AttackConfig, AttackResult


class BruteForceAttack(AttackBackend):
    def run(self, samples: LWEPublicSamples, config: AttackConfig) -> AttackResult:
        A, b, n, q = samples.A, samples.b, samples.n, samples.q
        m = config.num_samples or samples.m

        A_sub = A[:m]
        b_sub = b[:m]

        start = time.perf_counter()

        try:
            for candidate in product(range(q), repeat=n):
                s = np.array(candidate, dtype=np.int64)
                residual = (A_sub @ s - b_sub) % q
                if int(np.max(residual)) <= q // 4:
                    runtime = time.perf_counter() - start
                    return AttackResult(
                        success=True,
                        recovered_secret=s,
                        secret_distance=None,
                        runtime_seconds=runtime,
                        memory_bytes=None,
                        retries_used=0,
                        backend="brute_force",
                    )
        except Exception as exc:
            runtime = time.perf_counter() - start
            return AttackResult(
                success=False,
                recovered_secret=None,
                secret_distance=None,
                runtime_seconds=runtime,
                memory_bytes=None,
                retries_used=0,
                backend="brute_force",
                error=str(exc),
            )

        runtime = time.perf_counter() - start
        return AttackResult(
            success=False,
            recovered_secret=None,
            secret_distance=None,
            runtime_seconds=runtime,
            memory_bytes=None,
            retries_used=0,
            backend="brute_force",
            error="exhausted search space",
        )
