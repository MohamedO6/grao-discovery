import hashlib
import json
from typing import Any


def canonical_json(payload: Any) -> str:
    """Serialize any JSON-compatible or Pydantic object deterministically."""
    if hasattr(payload, "model_dump"):
        payload = payload.model_dump(mode="json")
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha256_bytes(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def sha256_obj(payload: Any) -> str:
    return sha256_text(canonical_json(payload))
