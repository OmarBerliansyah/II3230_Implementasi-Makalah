"""JWT ES256 signing and verification, password hashing."""

from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec


ALGORITHM = "ES256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60
DEFAULT_KEY_DIR = Path(__file__).resolve().parents[2] / "keys"


def _password_context():
    from passlib.context import CryptContext

    return CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(plain: str) -> str:
    return _password_context().hash(plain)


def verify_password(plain: str, hashed: str) -> bool:
    return _password_context().verify(plain, hashed)


def _load_private_key() -> str:
    path = os.getenv("JWT_PRIVATE_KEY_PATH", str(DEFAULT_KEY_DIR / "jwt_private.pem"))
    with open(path) as f:
        return f.read()


def _load_public_key() -> str:
    path = os.getenv("JWT_PUBLIC_KEY_PATH", str(DEFAULT_KEY_DIR / "jwt_public.pem"))
    with open(path) as f:
        return f.read()


def create_access_token(subject: str, expires_minutes: int = ACCESS_TOKEN_EXPIRE_MINUTES) -> str:
    from jose import jwt

    expire = datetime.now(timezone.utc) + timedelta(minutes=expires_minutes)
    payload = {"sub": subject, "exp": expire}
    return jwt.encode(payload, _load_private_key(), algorithm=ALGORITHM)


def decode_access_token(token: str) -> dict:
    from jose import jwt

    return jwt.decode(token, _load_public_key(), algorithms=[ALGORITHM])


def generate_ec_keypair(out_dir: str | Path = DEFAULT_KEY_DIR) -> None:
    """Generate an EC P-256 keypair and write PEM files to out_dir.

    Run once during development setup:
        python -c "from app.core.security import generate_ec_keypair; generate_ec_keypair()"
    """
    key_dir = Path(out_dir)
    key_dir.mkdir(parents=True, exist_ok=True)
    key = ec.generate_private_key(ec.SECP256R1())

    priv_pem = key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.TraditionalOpenSSL,
        serialization.NoEncryption(),
    )
    pub_pem = key.public_key().public_bytes(
        serialization.Encoding.PEM,
        serialization.PublicFormat.SubjectPublicKeyInfo,
    )

    with open(key_dir / "jwt_private.pem", "wb") as f:
        f.write(priv_pem)
    with open(key_dir / "jwt_public.pem", "wb") as f:
        f.write(pub_pem)
