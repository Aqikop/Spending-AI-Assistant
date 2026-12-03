"""Cache keys and ResponseCache (in-memory, bounded)."""

from __future__ import annotations

import copy
import hashlib
import json
import threading
from collections import OrderedDict
from typing import Any

from app.domain.models import CrowdStats, EvidenceBundle


def _digest(payload: object) -> str:
    raw = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def bundle_cache_key(bundle: EvidenceBundle, salt: str = "") -> str:
    """Key for call 1 and for a retry base.

    receiver_id is Field(exclude=True), so model_dump leaves it out. It is added back here,
    otherwise two receivers with the same name and message would share one cache entry.
    Put the prompt version and model id in salt, so changing either drops old entries.
    """
    return _digest({
        "bundle": bundle.model_dump(mode="json"),
        "receiver_id": bundle.transaction.receiver_id,
        "salt": salt,
    })


def tool_result_key(bundle_key: str, stats: CrowdStats | None) -> str:
    """Key for call 2. The crowd stats change per session (promoted taps), so they are part of it."""
    stats_part = "none" if stats is None else _digest(stats.model_dump(mode="json"))
    return f"{bundle_key}:tool:{stats_part}"


class ResponseCache:
    """Least-recently-used map of key -> dict. Values are copied in and out, so a caller
    that edits a returned dict cannot change what is stored."""

    def __init__(self, max_entries: int = 512) -> None:
        if max_entries < 1:
            raise ValueError("max_entries must be >= 1")
        self._max = max_entries
        self._data: OrderedDict[str, dict[str, Any]] = OrderedDict()
        self._lock = threading.Lock()

    def get(self, key: str) -> dict[str, Any] | None:
        with self._lock:
            value = self._data.get(key)
            if value is None:
                return None
            self._data.move_to_end(key)
            return copy.deepcopy(value)

    def put(self, key: str, value: dict[str, Any]) -> None:
        with self._lock:
            self._data[key] = copy.deepcopy(value)
            self._data.move_to_end(key)
            while len(self._data) > self._max:
                self._data.popitem(last=False)

    def clear(self) -> None:
        with self._lock:
            self._data.clear()

    def delete(self, key: str) -> None:
        with self._lock:
            self._data.pop(key, None)

    def __len__(self) -> int:
        with self._lock:
            return len(self._data)