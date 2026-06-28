import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core.attacks.lll_attack import _extract_secret
from core.attacks.lwe_embedding import build_embedding_lattice


class LWEEmbeddingTests(unittest.TestCase):
    def test_embedding_places_public_vector_in_sample_block(self) -> None:
        A = np.array([[1, 2], [3, 4], [5, 6]], dtype=np.int64)
        b = np.array([7, 8, 9], dtype=np.int64)

        lattice = build_embedding_lattice(A, b, q=11, scale=1.0)

        self.assertEqual(lattice.shape, (6, 6))
        np.testing.assert_array_equal(lattice[:2, :2], np.eye(2, dtype=np.int64))
        np.testing.assert_array_equal(lattice[:2, 2:5], A.T)
        np.testing.assert_array_equal(lattice[2:5, 2:5], 11 * np.eye(3, dtype=np.int64))
        np.testing.assert_array_equal(lattice[5, 2:5], b)

    def test_extract_secret_accepts_sign_flipped_short_vector(self) -> None:
        A = np.array([[4, 9], [8, 3], [7, 6]], dtype=np.int64)
        secret = np.array([1, 0], dtype=np.int64)
        error = np.array([1, -1, 0], dtype=np.int64)
        q = 17
        b = (A @ secret + error) % q
        reduced_basis = np.array([[-1, 0, 1, -1, 0, 1]], dtype=np.int64)

        recovered = _extract_secret(reduced_basis, A, b, q)

        np.testing.assert_array_equal(recovered, secret)


if __name__ == "__main__":
    unittest.main()
