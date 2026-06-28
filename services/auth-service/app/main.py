from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .routes import auth_router

app = FastAPI(
    title="Auth Service",
    description="User registration, login, and JWT ES256 token issuance",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)


@app.get("/health")
def health():
    return {"status": "ok", "service": "auth-service"}
