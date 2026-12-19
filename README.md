# IBKR Value Investing System

A Python scanner and research tool on IBKR TWS **Paper Trading** (`127.0.0.1:7497`) that finds mid/large-cap US stock candidates in Technology, Cybersecurity, Energy, and Metals & Mining for **manual** review. It never places orders.

- **Governing specification:** `docs/IBKR_Master_Plan_v4_4_Merged.md` (frozen, authoritative)
- **Environment and entitlement evidence:** `docs/V4_ENVIRONMENT_AND_ENTITLEMENT_ADDENDUM.md`
- **Start here for any AI agent:** `docs/00_START_HERE.md`
- **Approvals log:** `docs/handoff/HANDOFF_APPROVALS_PATCH_2026-12-19.md`

## Status

- Phase 0 (project audit): accepted. See `docs/IMPLEMENTATION_GAP_ANALYSIS.md`.
- Phase 1 (secure Paper connection and diagnostics): implemented, 87 tests pass, **awaiting your run against TWS Paper and your acceptance**. See `docs/PHASE1_REPORT.md`.
- Phase 2 is not started and not authorized.

## Quick start (Windows, TWS Paper running)

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
python -m pytest -q
python scripts\phase1_diagnostics.py --dry-run
python scripts\phase1_diagnostics.py
```

## Layout

| Path | Content |
|---|---|
| `docs/` | Master plan, addendum, start-here guide, approvals |
| `src/ibkr_value/` | Phase 1 modules: config, guards, error classification, request IDs, rate limiting, client-ID registry, attestation, connection |
| `tests/` | Unit tests, an offline fake TWS, and the safety scan test |
| `scripts/` | `phase1_diagnostics.py` (Paper-only diagnostics) and `safety_scan.py` |
| `config/` | `environment_attestation.json` (manual attestations; no account numbers) |
| `diagnostics/` | The two diagnostic scripts used on 2026-12-16 (capability audit, generic filter test) with READMEs and `.bat` launchers |
| `evidence/` | Raw outputs of those two runs (immutable; never overwrite) |
| `PROJECT_STATUS.md`, `AGENT_HANDOFF.md`, `handoffs/` | Current status and agent continuity records |
| `SHA256SUMS` | SHA-256 of every tracked file; check with `sha256sum -c SHA256SUMS` |

## Rules that never change

Paper only, never port 7496. No order code. IBKR-only company and financial data (Option A). No TWS or subscription changes by code. No tokens, account numbers, or API logs in this repository.

The NVDA DCF study, the `draft/` folder, and the `.skill` package are **not** part of this repository.
