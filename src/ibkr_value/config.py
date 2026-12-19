"""Single source of configuration (Master Plan Phase 1, step 1).

Defaults describe TWS Paper Trading on the local machine. Nothing here enables
Live trading; ``guards.assert_paper_only`` refuses anything else.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, replace
from typing import Mapping, Optional

PAPER_PORT = 7497
LIVE_PORTS = frozenset({7496, 4001})  # TWS live, IB Gateway live  # safety-scan: allow
LOCAL_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})
DEFAULT_CLIENT_ID = 31

# Client IDs already used by the project's own scripts (Master Plan section 3).
RESERVED_CLIENT_IDS = {
    12: "scanners (user scripts)",
    13: "quotes (user scripts)",
    21: "capability audit (diagnostics)",
    23: "generic filter test (diagnostics)",
}

ENV_PREFIX = "IBKR_"


class ConfigError(ValueError):
    """Raised for malformed configuration values."""


@dataclass(frozen=True)
class Settings:
    host: str = "127.0.0.1"
    port: int = PAPER_PORT
    client_id: int = DEFAULT_CLIENT_ID
    environment: str = "PAPER"
    # Paper account identifiers start with these prefixes (2026-12-16 evidence: "DU").
    allowed_account_prefixes: tuple = ("DU",)
    connect_timeout: float = 15.0
    account_wait_timeout: float = 10.0
    request_timeout: float = 20.0
    # Conservative default below IBKR's documented API message-rate limit
    # (documented as 50 messages/second; verify against current IBKR docs).
    messages_per_second: int = 40
    scanner_pause_seconds: float = 2.5  # pause used between scans in the 2026-12-16 filter test
    output_dir: str = "output"
    lock_dir: str = ".client_locks"
    allow_reserved_client_ids: bool = False
    # Informational: versions recorded in the 2026-12-16 evidence. A mismatch warns, never blocks.
    expected_python: str = "3.12.6"
    expected_ibapi: str = "9.81.1.post1"

    def with_overrides(self, **kwargs) -> "Settings":
        return replace(self, **kwargs)


def _int(name: str, raw: str) -> int:
    try:
        return int(raw.strip())
    except (TypeError, ValueError, AttributeError):
        raise ConfigError(f"{name} must be an integer, got {raw!r}") from None


def _float(name: str, raw: str) -> float:
    try:
        return float(raw.strip())
    except (TypeError, ValueError, AttributeError):
        raise ConfigError(f"{name} must be a number, got {raw!r}") from None


def load_settings(env: Optional[Mapping[str, str]] = None, **overrides) -> Settings:
    """Build Settings from defaults, then ``IBKR_*`` environment variables, then overrides."""
    env = os.environ if env is None else env
    values = {}

    def get(key: str) -> Optional[str]:
        return env.get(ENV_PREFIX + key)

    if get("HOST") is not None:
        values["host"] = get("HOST").strip()
    if get("PORT") is not None:
        values["port"] = _int("IBKR_PORT", get("PORT"))
    if get("CLIENT_ID") is not None:
        values["client_id"] = _int("IBKR_CLIENT_ID", get("CLIENT_ID"))
    if get("ENVIRONMENT") is not None:
        values["environment"] = get("ENVIRONMENT").strip().upper()
    if get("ACCOUNT_PREFIXES") is not None:
        prefixes = tuple(p.strip().upper() for p in get("ACCOUNT_PREFIXES").split(",") if p.strip())
        values["allowed_account_prefixes"] = prefixes
    if get("CONNECT_TIMEOUT") is not None:
        values["connect_timeout"] = _float("IBKR_CONNECT_TIMEOUT", get("CONNECT_TIMEOUT"))
    if get("OUTPUT_DIR") is not None:
        values["output_dir"] = get("OUTPUT_DIR").strip()
    values.update(overrides)

    settings = Settings(**values)
    _validate(settings)
    return settings


def _validate(s: Settings) -> None:
    if not (1 <= s.port <= 65535):
        raise ConfigError(f"port out of range: {s.port}")
    if s.client_id < 1:
        raise ConfigError(f"client_id must be >= 1, got {s.client_id}")
    if not s.host:
        raise ConfigError("host must not be empty")
    if s.connect_timeout <= 0 or s.request_timeout <= 0 or s.account_wait_timeout <= 0:
        raise ConfigError("timeouts must be positive")
    if s.messages_per_second < 1:
        raise ConfigError("messages_per_second must be >= 1")
    if not s.allowed_account_prefixes:
        raise ConfigError("allowed_account_prefixes must not be empty")
