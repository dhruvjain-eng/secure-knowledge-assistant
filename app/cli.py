"""python -m app.cli bootstrap   -> build index + create demo keys (hashes only stored in data/keys.json)."""
from __future__ import annotations

import json
import sys

from . import auth, config, store


def bootstrap():
    store.get_index()  # builds if missing / data changed
    print(f"index ready ({config.CHUNK_MODE})")
    demo = config.KEYS_FILE.parent / "demo_keys.json"
    if not config.KEYS_FILE.exists():
        raw = {
            "hr": auth.add_key("hr_key", "hr"),
            "finance": auth.add_key("finance_key", "finance"),
            "general": auth.add_key("general_key", "general"),
            "revoked": auth.add_key("revoked_key", "general", revoked=True),
        }
        demo.write_text(json.dumps(raw, indent=2))  # gitignored; demo/testing only
        print("demo keys written to", demo)


if __name__ == "__main__":
    {"bootstrap": bootstrap}[sys.argv[1]]()
