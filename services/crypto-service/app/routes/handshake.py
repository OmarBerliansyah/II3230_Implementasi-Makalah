"""Handshake endpoints: challenge and verify."""

import os
import uuid

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from ..core.lwe import generate_keypair, generate_params, verify_response

router = APIRouter(prefix="/handshake", tags=["handshake"])

# In-memory session store (replace with Redis or DB in production)
_sessions: dict[str, dict] = {}


class ChallengeResponse(BaseModel):
    session_id: str
    A: list[list[int]]
    b: list[int]
    n: int
    q: int
    m: int
    noise_bound: int
    secret_distribution: str


class VerifyRequest(BaseModel):
    session_id: str
    b_client: list[int]


class VerifyResponse(BaseModel):
    accepted: bool
    session_id: str


@router.post("/challenge", response_model=ChallengeResponse)
def create_challenge():
    """Generate a new LWE challenge and return public samples."""
    params = generate_params()
    keypair = generate_keypair(params, seed=int.from_bytes(os.urandom(4), "little"))
    session_id = str(uuid.uuid4())

    _sessions[session_id] = {
        "A": keypair["A"],
        "b_server": keypair["b"],
        "s": keypair["s"],
        "params": params,
    }

    return ChallengeResponse(
        session_id=session_id,
        A=keypair["A"],
        b=keypair["b"],
        n=params["n"],
        q=params["q"],
        m=params["m"],
        noise_bound=params["noise_bound"],
        secret_distribution=params["secret_distribution"],
    )


@router.post("/verify", response_model=VerifyResponse)
def verify_challenge(req: VerifyRequest):
    """Verify a client handshake response."""
    session = _sessions.get(req.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    accepted = verify_response(
        b_server=session["b_server"],
        b_client=req.b_client,
        q=session["params"]["q"],
        noise_bound=session["params"]["noise_bound"],
    )

    if not accepted:
        raise HTTPException(status_code=400, detail="Handshake verification failed")

    return VerifyResponse(accepted=True, session_id=req.session_id)
