"""API-key auth. Keys are stored only as SHA-256 hashes; team comes from the key, never the question."""
from __future__ import annotations

import hashlib
import hmac
import json
import secrets
from dataclasses import dataclass
from typing import Mapping

from . import config

KEY_PREFIX = "ske_"


@dataclass(frozen=True)
class Principal:
    key_id: str
    team: str

    @property
    def teams(self) -> set[str]:
        return {self.team, "all"}


def hash_key(raw: str) -> str:
    return hashlib.sha256(raw.encode()).hexdigest()


def _load() -> list[dict]:
    if not config.KEYS_FILE.exists():
        return []
    return json.loads(config.KEYS_FILE.read_text()).get("keys", [])


def authenticate(raw: str | None) -> Principal | None:
    if not raw:
        return None
    h = hash_key(raw.strip())
    found = None
    for k in _load():  # no early exit: constant-ish time
        if hmac.compare_digest(k["hash"], h) and not k.get("revoked"):
            found = Principal(k["id"], k["team"])
    return found


def extract_key(headers: Mapping[str, str]) -> str | None:
    h = {k.lower(): v for k, v in headers.items()}
    if h.get("x-api-key"):
        return h["x-api-key"]
    a = h.get("authorization", "")
    return a[7:] if a.lower().startswith("bearer ") else None


def add_key(key_id: str, team: str, revoked: bool = False) -> str:
    """Create a key, store only its hash, return the raw key (shown once)."""
    raw = KEY_PREFIX + secrets.token_urlsafe(24)
    keys = [k for k in _load() if k["id"] != key_id]
    keys.append({"id": key_id, "team": team, "hash": hash_key(raw), "revoked": revoked})
    config.KEYS_FILE.parent.mkdir(parents=True, exist_ok=True)
    config.KEYS_FILE.write_text(json.dumps({"keys": keys}, indent=2))
    return raw
