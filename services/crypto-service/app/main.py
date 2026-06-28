from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .routes import handshake_router, params_router

app = FastAPI(
    title="Crypto Service",
    description="Toy-LWE key exchange and handshake service",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(handshake_router)
app.include_router(params_router)


@app.get("/health")
def health():
    return {"status": "ok", "service": "crypto-service"}
