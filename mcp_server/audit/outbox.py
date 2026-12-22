"""Append-only outbox audit writer with idempotency key deduplication."""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def get_data_dir(data_dir: str | Path | None = None) -> Path:
    """Resolve DATA_DIR from argument or environment."""
    return Path(data_dir or os.getenv("DATA_DIR", "./data"))


def outbox_file(data_dir: str | Path | None = None) -> Path:
    """Return path to the append-only outbox JSONL file."""
    out_dir = get_data_dir(data_dir) / "outbox"
    out_dir.mkdir(parents=True, exist_ok=True)
    return out_dir / "actions.jsonl"


def find_by_idempotency_key(
    tool_name: str,
    idempotency_key: str,
    data_dir: str | Path | None = None,
) -> dict[str, Any] | None:
    """Return previously recorded outbox entry if idempotency_key already exists for tool_name."""
    path = outbox_file(data_dir)
    if not path.exists():
        return None
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            entry = json.loads(line)
        except json.JSONDecodeError:
            continue
        if entry.get("tool") == tool_name and entry.get("idempotency_key") == idempotency_key:
            return entry
    return None


def append_outbox_record(
    tool_name: str,
    idempotency_key: str,
    payload: dict[str, Any],
    data_dir: str | Path | None = None,
) -> tuple[dict[str, Any], bool]:
    """
    Append an audit record to DATA_DIR/outbox/actions.jsonl.

    Returns (record, created) where created=False if idempotency_key was already recorded.
    """
    existing = find_by_idempotency_key(tool_name, idempotency_key, data_dir=data_dir)
    if existing is not None:
        return existing, False

    record: dict[str, Any] = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "tool": tool_name,
        "idempotency_key": idempotency_key,
        **payload,
    }
    path = outbox_file(data_dir)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")
    return record, True
