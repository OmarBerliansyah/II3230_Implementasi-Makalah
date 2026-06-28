from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .routes import messages_router

app = FastAPI(
    title="Message Service",
    description="Encrypted message storage (AES-GCM ciphertext and nonce metadata)",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(messages_router)


@app.get("/health")
def health():
    return {"status": "ok", "service": "message-service"}