"""Message storage and retrieval endpoints."""

import base64
import binascii
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from ..core.crypto import NONCE_SIZE

router = APIRouter(prefix="/messages", tags=["messages"])

# In-memory store: room_id -> list of message records
_rooms: dict[str, list[dict]] = {}


class SendMessageRequest(BaseModel):
    room_id: str
    sender: str
    ciphertext_b64: str     # base64-encoded AES-GCM ciphertext (includes tag)
    nonce_b64: str          # base64-encoded 12-byte nonce
    session_id: str         # crypto-service session_id that produced the key


class MessageRecord(BaseModel):
    message_id: str
    room_id: str
    sender: str
    ciphertext_b64: str
    nonce_b64: str
    session_id: str
    timestamp: str


def _decode_base64_field(value: str, field_name: str) -> bytes:
    try:
        return base64.b64decode(value, validate=True)
    except binascii.Error as exc:
        raise HTTPException(status_code=422, detail=f"{field_name} must be valid base64") from exc


@router.post("/send", response_model=MessageRecord, status_code=201)
def send_message(req: SendMessageRequest):
    """Store an encrypted message in a room."""
    _decode_base64_field(req.ciphertext_b64, "ciphertext_b64")
    nonce = _decode_base64_field(req.nonce_b64, "nonce_b64")
    if len(nonce) != NONCE_SIZE:
        raise HTTPException(status_code=422, detail=f"nonce_b64 must decode to {NONCE_SIZE} bytes")

    record = {
        "message_id": str(uuid.uuid4()),
        "room_id": req.room_id,
        "sender": req.sender,
        "ciphertext_b64": req.ciphertext_b64,
        "nonce_b64": req.nonce_b64,
        "session_id": req.session_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    _rooms.setdefault(req.room_id, []).append(record)
    return MessageRecord(**record)


@router.get("/room/{room_id}", response_model=list[MessageRecord])
def list_messages(room_id: str):
    """Return all messages in a room (ciphertext only)."""
    return [MessageRecord(**m) for m in _rooms.get(room_id, [])]
