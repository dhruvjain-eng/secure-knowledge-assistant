"""Append-only JSONL audit log: time, team, tool, query, outcome. Never raw keys or document text."""
from __future__ import annotations

import json
import re
import threading
from datetime import datetime, timezone

from . import config
from .auth import Principal

_lock = threading.Lock()
_KEY_RE = re.compile(r"ske_[A-Za-z0-9_\-]+")


def log(tool: str, outcome: str, principal: Principal | None = None, query: str = "",
        results: int = 0, status: int = 200) -> None:
    rec = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "team": principal.team if principal else "unknown",
        "key_id": principal.key_id if principal else None,
        "tool": tool,
        "query": _KEY_RE.sub("[redacted-key]", query)[:500],
        "outcome": outcome,
        "results": results,
        "status": status,
    }
    config.LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    with _lock, config.LOG_FILE.open("a") as f:
        f.write(json.dumps(rec) + "\n")
