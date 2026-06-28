"""Unit tests for the Toy-LWE generator."""

import pathlib
import sys
import unittest

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))

from app.core.lwe import generate_keypair, generate_params, hkdf_derive_key


class ToyLWETests(unittest.TestCase):
    def test_lwe_relation_holds(self) -> None:
        params = generate_params(n=8, q=97, m=16, noise_bound=3)
        keypair = generate_keypair(params, seed=42)

        A = np.array(keypair["A"], dtype=np.int64)
        b = np.array(keypair["b"], dtype=np.int64)
        secret = np.array(keypair["s"], dtype=np.int64)
        q = params["q"]

        residual = (A @ secret - b) % q
        folded = np.where(residual > q // 2, residual - q, residual)
        self.assertLessEqual(np.max(np.abs(folded)), params["noise_bound"])

    def test_lwe_deterministic_with_same_seed(self) -> None:
        params = generate_params(n=8, q=97, m=16, noise_bound=3)
        first_keypair = generate_keypair(params, seed=7)
        second_keypair = generate_keypair(params, seed=7)

        self.assertEqual(first_keypair["A"], second_keypair["A"])
        self.assertEqual(first_keypair["b"], second_keypair["b"])
        self.assertEqual(first_keypair["s"], second_keypair["s"])

    def test_lwe_different_seeds_produce_different_instances(self) -> None:
        params = generate_params(n=8, q=97, m=16, noise_bound=3)
        first_keypair = generate_keypair(params, seed=1)
        second_keypair = generate_keypair(params, seed=2)

        self.assertNotEqual(first_keypair["A"], second_keypair["A"])

    def test_default_secret_distribution_is_binary(self) -> None:
        params = generate_params(n=8, q=97, m=16, noise_bound=3)
        keypair = generate_keypair(params, seed=42)

        self.assertEqual(params["secret_distribution"], "binary")
        self.assertTrue(set(keypair["s"]).issubset({0, 1}))

    def test_uniform_secret_distribution_is_available(self) -> None:
        params = generate_params(
            n=8,
            q=97,
            m=16,
            noise_bound=3,
            secret_distribution="uniform",
        )
        keypair = generate_keypair(params, seed=42)

        self.assertTrue(any(component > 1 for component in keypair["s"]))

    def test_hkdf_output_length(self) -> None:
        key = hkdf_derive_key(b"shared_material_test", length=32)

        self.assertEqual(len(key), 32)

    def test_hkdf_deterministic(self) -> None:
        first_key = hkdf_derive_key(b"material", salt=b"salt", info=b"info", length=32)
        second_key = hkdf_derive_key(b"material", salt=b"salt", info=b"info", length=32)

        self.assertEqual(first_key, second_key)

    def test_hkdf_different_inputs_produce_different_keys(self) -> None:
        first_key = hkdf_derive_key(b"material_a", length=32)
        second_key = hkdf_derive_key(b"material_b", length=32)

        self.assertNotEqual(first_key, second_key)


if __name__ == "__main__":
    unittest.main()
