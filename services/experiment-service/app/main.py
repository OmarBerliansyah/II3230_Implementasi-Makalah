from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .routes import experiments_router

app = FastAPI(
    title="Experiment Service",
    description="Ingests and displays agent experiment logs",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(experiments_router)


@app.get("/health")
def health():
    return {"status": "ok", "service": "experiment-service"}
