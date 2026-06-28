"""Public parameter endpoint (attacked by the attacker agent)."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from ..routes.handshake import _sessions

router = APIRouter(prefix="", tags=["params"])


class PublicParams(BaseModel):
    session_id: str
    A: list[list[int]]
    b: list[int]
    n: int
    q: int
    m: int
    noise_bound: int
    secret_distribution: str


@router.get("/params", response_model=PublicParams)
def get_public_params(session_id: str):
    """Return the public LWE samples for an existing session.

    This endpoint intentionally exposes only the public components (A, b).
    The secret s is never returned.
    """
    session = _sessions.get(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    params = session["params"]
    return PublicParams(
        session_id=session_id,
        A=session["A"],
        b=session["b_server"],
        n=params["n"],
        q=params["q"],
        m=params["m"],
        noise_bound=params["noise_bound"],
        secret_distribution=params["secret_distribution"],
    )
