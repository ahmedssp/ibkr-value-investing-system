#!/usr/bin/env python3
"""Phase 1 diagnostics: Paper-only connection check (read-only, no orders).

  python scripts/phase1_diagnostics.py --dry-run   # guards and configuration only, no network
  python scripts/phase1_diagnostics.py             # needs TWS Paper running with the API enabled

Exit codes: 0 ok, 2 refused by a guard or invalid configuration, 3 connection or diagnostics failure.
Configuration comes from IBKR_* environment variables (see src/ibkr_value/config.py).
No account numbers or balances are requested, printed, or stored.
"""
from __future__ import annotations

import argparse
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ibkr_value.attestation import load_attestations  # noqa: E402
from ibkr_value.client_registry import ClientIdError, validate_client_id  # noqa: E402
from ibkr_value.config import ConfigError, load_settings  # noqa: E402
from ibkr_value.connection import IBKRConnection, IBKRConnectionError  # noqa: E402
from ibkr_value.diagnostics import environment_info, write_report  # noqa: E402
from ibkr_value.guards import GuardError, assert_paper_only  # noqa: E402


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Paper-only connection diagnostics (read-only).")
    parser.add_argument("--dry-run", action="store_true", help="validate configuration and guards; no network")
    parser.add_argument("--client-id", type=int, help="override IBKR_CLIENT_ID")
    parser.add_argument("--output-dir", help="override IBKR_OUTPUT_DIR")
    args = parser.parse_args(argv)

    overrides = {}
    if args.client_id is not None:
        overrides["client_id"] = args.client_id
    if args.output_dir:
        overrides["output_dir"] = args.output_dir
    try:
        settings = load_settings(**overrides)
    except ConfigError as exc:
        print(f"CONFIG ERROR: {exc}")
        return 2

    print("=" * 66)
    print("IBKR PHASE 1 DIAGNOSTICS — PAPER ONLY — READ ONLY (no orders)")
    print(f"Target: {settings.host}:{settings.port} | client ID {settings.client_id} | env {settings.environment}")
    print("=" * 66)
    try:
        assert_paper_only(settings)
        validate_client_id(settings)
    except (GuardError, ClientIdError) as exc:
        print(f"REFUSED: {exc}")
        return 2

    env = environment_info(settings)
    print(f"Python {env['python']} | ibapi {env['ibapi']}")
    for w in env["warnings"]:
        print(f"WARNING: {w}")
    att_path = ROOT / "config" / "environment_attestation.json"
    if att_path.exists():
        print(f"Environment attestation records: {len(load_attestations(att_path))} (manual, see {att_path.name})")

    if args.dry_run:
        print("DRY RUN: guards passed. No connection was made.")
        return 0

    try:
        with IBKRConnection(settings) as conn:
            server_time = conn.request_server_time()
            report = conn.diagnostics(server_time)
    except GuardError as exc:
        print(f"REFUSED: {exc}")
        return 2
    except (IBKRConnectionError, ClientIdError) as exc:
        print(f"CONNECTION FAILED: {exc}")
        return 3

    path = write_report(settings.output_dir, report)
    cats = Counter(e["category"] for e in report["errors"])
    print(f"Server time (UTC): {report['connection']['server_time_utc']}")
    print(f"Server version: {report['connection']['server_version']} | nextValidId received: "
          f"{report['connection']['next_valid_id_received']}")
    print(f"Accounts: {report['accounts']['accounts_reported']} reported, prefixes {report['accounts']['account_prefixes_only']}")
    print(f"Messages by category: {dict(cats) or 'none'}")
    print(f"Report written: {path}")
    if server_time is None or not report["connection"]["next_valid_id_received"]:
        print("INCOMPLETE: server time or nextValidId missing.")
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
