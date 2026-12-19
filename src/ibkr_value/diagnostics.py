"""Run diagnostics (Phase 1 step 4). Never records account numbers or balances."""
from __future__ import annotations

import json
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional, Sequence

from .config import Settings

SCHEMA_VERSION = 1


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def ibapi_version() -> Optional[str]:
    try:
        from importlib import metadata
        return metadata.version("ibapi")
    except Exception:
        try:
            import ibapi  # type: ignore
            return getattr(ibapi, "__version__", None)
        except Exception:
            return None


def environment_info(settings: Settings) -> dict:
    py = platform.python_version()
    ib = ibapi_version()
    warnings = []
    if py != settings.expected_python:
        warnings.append(f"Python {py} differs from the evidence runs ({settings.expected_python}); recorded, not blocked")
    if ib != settings.expected_ibapi:
        warnings.append(f"ibapi {ib} differs from the evidence runs ({settings.expected_ibapi}); recorded, not blocked")
    return {"python": py, "ibapi": ib, "platform": platform.platform(), "warnings": warnings}


def account_summary(account_prefixes: Sequence[str], count: int) -> dict:
    """Prefix hints and a count only. Account numbers are never stored."""
    return {"accounts_reported": count, "account_prefixes_only": list(account_prefixes)}


def build_report(settings: Settings, *, server_version: Any, tws_connection_time: Any,
                 server_time_utc: Optional[str], next_valid_id_received: bool,
                 accounts: dict, errors: list) -> dict:
    return {
        "schema_version": SCHEMA_VERSION,
        "generated_utc": utc_now(),
        "environment": environment_info(settings),
        "connection": {
            "host": settings.host, "port": settings.port, "client_id": settings.client_id,
            "environment_setting": settings.environment,
            "next_valid_id_received": next_valid_id_received,
            "server_version": server_version,
            "tws_connection_time": str(tws_connection_time) if tws_connection_time is not None else None,
            "server_time_utc": server_time_utc,
        },
        "accounts": accounts,
        "market_data_type_configured": None,  # Phase 4 records the type actually received
        "read_only_api": "MANUAL_ATTESTATION (see config/environment_attestation.json)",
        "errors": errors,
    }


def write_report(output_dir: str, report: dict) -> Path:
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    path = out / f"phase1_diagnostics_{stamp}.json"
    path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return path
