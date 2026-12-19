# IBKR Value Investing System

A Python scanner and research tool on IBKR TWS **Paper Trading** (`127.0.0.1:7497`) that finds mid/large-cap US stock candidates in Technology, Cybersecurity, Energy, and Metals & Mining for **manual** review. It never places orders.

- **Governing specification:** `docs/IBKR_Master_Plan_v4_4_Merged.md` (frozen, authoritative)
- **Environment and entitlement evidence:** `docs/V4_ENVIRONMENT_AND_ENTITLEMENT_ADDENDUM.md`
- **Start here for any AI agent:** `docs/00_START_HERE.md`
- **Approvals log:** `docs/handoff/HANDOFF_APPROVALS_PATCH_2026-12-19.md`

## Status

- Repository set up from the Google Drive baseline (provisional layout; see `docs/handoff/`).
- Phase 0 (project audit) is complete and READY_FOR_REVIEW: see `docs/IMPLEMENTATION_GAP_ANALYSIS.md`, `PROJECT_STATUS.md`, and `AGENT_HANDOFF.md`. **Phase 1 is not started and not authorized.** No application code exists yet beyond the two diagnostic scripts.

## Layout

| Path | Content |
|---|---|
| `docs/` | Master plan, addendum, start-here guide, approvals |
| `diagnostics/` | The two diagnostic scripts used on 2026-12-16 (capability audit, generic filter test) with READMEs and `.bat` launchers |
| `evidence/` | Raw outputs of those two runs (immutable; never overwrite) |
| `PROJECT_STATUS.md`, `AGENT_HANDOFF.md`, `handoffs/` | Current status and agent continuity records |
| `SHA256SUMS` | SHA-256 of every tracked file; check with `sha256sum -c SHA256SUMS` |

## Rules that never change

Paper only, never port 7496. No order code. IBKR-only company and financial data (Option A). No TWS or subscription changes by code. No tokens, account numbers, or API logs in this repository.

The NVDA DCF study, the `draft/` folder, and the `.skill` package are **not** part of this repository.
