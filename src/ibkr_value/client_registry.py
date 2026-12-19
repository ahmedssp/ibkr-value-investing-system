"""Client-ID registry: refuse two open connections sharing one client ID.

Uses cooperative lock files (created exclusively). It deliberately does NOT probe
process IDs: on Windows ``os.kill(pid, 0)`` would terminate the process. A stale lock
left by a crash is removed explicitly with ``force_release``.
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from .config import RESERVED_CLIENT_IDS, Settings


class ClientIdError(RuntimeError):
    pass


class ClientIdInUseError(ClientIdError):
    pass


def validate_client_id(settings: Settings) -> None:
    if settings.client_id in RESERVED_CLIENT_IDS and not settings.allow_reserved_client_ids:
        raise ClientIdError(
            f"client ID {settings.client_id} is reserved for {RESERVED_CLIENT_IDS[settings.client_id]}; "
            "choose another ID or set allow_reserved_client_ids deliberately"
        )


class ClientIdLease:
    def __init__(self, path: Path, client_id: int) -> None:
        self.path, self.client_id = path, client_id
        self.released = False

    def release(self) -> None:
        if not self.released:
            try:
                self.path.unlink()
            except FileNotFoundError:
                pass
            self.released = True

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.release()


class ClientIdRegistry:
    def __init__(self, lock_dir: str) -> None:
        self.lock_dir = Path(lock_dir)

    def _path(self, client_id: int) -> Path:
        return self.lock_dir / f"client_{client_id}.lock"

    def describe(self, client_id: int) -> Optional[dict]:
        try:
            return json.loads(self._path(client_id).read_text(encoding="utf-8"))
        except FileNotFoundError:
            return None
        except (OSError, ValueError):
            return {"unreadable": True}

    def acquire(self, client_id: int, role: str = "application") -> ClientIdLease:
        self.lock_dir.mkdir(parents=True, exist_ok=True)
        path = self._path(client_id)
        info = {"pid": os.getpid(), "role": role,
                "acquired_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        try:
            fd = os.open(str(path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            raise ClientIdInUseError(
                f"client ID {client_id} is already leased: {self.describe(client_id)}. "
                "If that run crashed, remove the lock with force_release()."
            ) from None
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(info, fh)
        return ClientIdLease(path, client_id)

    def force_release(self, client_id: int) -> bool:
        try:
            self._path(client_id).unlink()
            return True
        except FileNotFoundError:
            return False
