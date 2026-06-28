"""Experiment log ingestion and retrieval endpoints.

The attacker agent POSTs run records here after each experiment.
The frontend dashboard GETs aggregated results for visualisation.
"""

import uuid
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

router = APIRouter(prefix="/experiments", tags=["experiments"])

_runs: list[dict] = []


class RunRecord(BaseModel):
    run_id: str | None = None
    strategy: str
    n: int
    m: int
    q: int
    noise_distribution: str
    noise_bound: int
    secret_distribution: str
    seed: int | None = None
    backend: str
    lll_delta: float
    bkz_block_size: int
    num_samples_used: int
    embedding_scale: float
    success: bool
    secret_distance: float | None = None
    runtime_seconds: float
    memory_bytes: int | None = None
    retries_used: int
    reward: float
    error: str | None = None
    episode: int


class RunRecordResponse(RunRecord):
    run_id: str
    ingested_at: str


@router.post("/runs", response_model=RunRecordResponse, status_code=201)
def ingest_run(record: RunRecord):
    """Accept a single experiment run record from the attacker agent."""
    doc = record.model_dump()
    doc["run_id"] = record.run_id or str(uuid.uuid4())[:8]
    doc["ingested_at"] = datetime.now(timezone.utc).isoformat()
    _runs.append(doc)
    return RunRecordResponse(**doc)


@router.post("/runs/batch", status_code=201)
def ingest_batch(records: list[RunRecord]):
    """Accept a batch of run records."""
    ingested = []
    for record in records:
        doc = record.model_dump()
        doc["run_id"] = record.run_id or str(uuid.uuid4())[:8]
        doc["ingested_at"] = datetime.now(timezone.utc).isoformat()
        _runs.append(doc)
        ingested.append(doc["run_id"])
    return {"ingested": len(ingested), "run_ids": ingested}


@router.get("/runs", response_model=list[RunRecordResponse])
def list_runs(
    strategy: str | None = Query(None),
    limit: int = Query(100, ge=1, le=1000),
):
    """List experiment runs, optionally filtered by strategy."""
    filtered = _runs if strategy is None else [r for r in _runs if r["strategy"] == strategy]
    return [RunRecordResponse(**r) for r in filtered[-limit:]]


@router.get("/summary")
def summary():
    """Return aggregate statistics across all stored runs."""
    if not _runs:
        return {"total_runs": 0}

    strategies = {}
    for r in _runs:
        s = r["strategy"]
        if s not in strategies:
            strategies[s] = {"total": 0, "successes": 0, "total_reward": 0.0}
        strategies[s]["total"] += 1
        strategies[s]["successes"] += int(r["success"])
        strategies[s]["total_reward"] += r["reward"]

    for s in strategies:
        t = strategies[s]["total"]
        strategies[s]["success_rate"] = round(strategies[s]["successes"] / t, 4)
        strategies[s]["avg_reward"] = round(strategies[s]["total_reward"] / t, 4)

    return {"total_runs": len(_runs), "by_strategy": strategies}
