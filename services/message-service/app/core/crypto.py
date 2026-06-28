"""AES-GCM encrypt/decrypt for message payloads.

Messages are encrypted with a session key derived via HKDF from the
LWE handshake output. This module handles only symmetric encryption;
key establishment is the responsibility of the crypto-service.
"""

import os

from cryptography.hazmat.primitives.ciphers.aead import AESGCM


NONCE_SIZE = 12  # 96-bit nonce for AES-GCM


def encrypt(plaintext: bytes, key: bytes) -> tuple[bytes, bytes]:
    """Encrypt plaintext with AES-256-GCM.

    Returns (ciphertext_with_tag, nonce). The nonce is randomly
    generated and must be stored alongside the ciphertext.
    """
    nonce = os.urandom(NONCE_SIZE)
    aesgcm = AESGCM(key)
    ciphertext = aesgcm.encrypt(nonce, plaintext, None)
    return ciphertext, nonce


def decrypt(ciphertext: bytes, key: bytes, nonce: bytes) -> bytes:
    """Decrypt AES-256-GCM ciphertext.

    Raises cryptography.exceptions.InvalidTag if authentication fails.
    """
    aesgcm = AESGCM(key)
    return aesgcm.decrypt(nonce, ciphertext, None)
