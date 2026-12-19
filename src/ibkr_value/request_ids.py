"""Central request-ID manager (replaces the hard-coded IDs of the diagnostic scripts)."""
from __future__ import annotations

import threading
from typing import Dict, Optional

# Each kind owns a block of 1000 IDs, so an ID in an error callback identifies its request type.
KIND_BASE = {"scanner": 1000, "contract": 2000, "market_data": 3000, "historical": 4000, "misc": 9000}
BLOCK_SIZE = 1000


class RequestIdExhausted(RuntimeError):
    pass


class RequestIdManager:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._next: Dict[str, int] = {kind: base for kind, base in KIND_BASE.items()}
        self._labels: Dict[int, str] = {}

    def next_id(self, kind: str, label: str = "") -> int:
        if kind not in KIND_BASE:
            raise KeyError(f"unknown request kind {kind!r}; expected one of {sorted(KIND_BASE)}")
        with self._lock:
            req_id = self._next[kind]
            if req_id >= KIND_BASE[kind] + BLOCK_SIZE:
                raise RequestIdExhausted(f"no request IDs left for kind {kind!r}")
            self._next[kind] = req_id + 1
            self._labels[req_id] = f"{kind}:{label}" if label else kind
            return req_id

    def describe(self, req_id: int) -> Optional[str]:
        with self._lock:
            return self._labels.get(req_id)

    @staticmethod
    def kind_of(req_id: int) -> Optional[str]:
        for kind, base in KIND_BASE.items():
            if base <= req_id < base + BLOCK_SIZE:
                return kind
        return None
