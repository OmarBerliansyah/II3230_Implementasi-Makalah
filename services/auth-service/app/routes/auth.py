"""Auth endpoints: register and login."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from ..core.security import create_access_token, hash_password, verify_password

router = APIRouter(prefix="/auth", tags=["auth"])

# In-memory user store (replace with SQLAlchemy + DB for production)
_users: dict[str, dict] = {}


class RegisterRequest(BaseModel):
    username: str = Field(min_length=3, max_length=64)
    password: str = Field(min_length=8, max_length=256)


class LoginRequest(BaseModel):
    username: str = Field(min_length=3, max_length=64)
    password: str = Field(min_length=8, max_length=256)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


@router.post("/register", status_code=201)
def register(req: RegisterRequest):
    if req.username in _users:
        raise HTTPException(status_code=409, detail="Username already taken")
    _users[req.username] = {"hashed_password": hash_password(req.password)}
    return {"message": "User registered successfully"}


@router.post("/login", response_model=TokenResponse)
def login(req: LoginRequest):
    user = _users.get(req.username)
    if not user or not verify_password(req.password, user["hashed_password"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    token = create_access_token(subject=req.username)
    return TokenResponse(access_token=token)
