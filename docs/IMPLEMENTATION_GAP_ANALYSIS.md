# IMPLEMENTATION GAP ANALYSIS — Phase 0

**Project:** IBKR Value Investing System · **Governing plan:** `docs/IBKR_Master_Plan_v4_4_Merged.md` (+ addendum)
**Date:** 2026-12-19 · **Status:** READY_FOR_REVIEW — awaiting the owner's acceptance. **Phase 1 is not started and not authorized.**
**Scope of this review:** read-only inspection of the repository as imported from the Google Drive baseline. No code was changed. No TWS/API activity was performed. The NVDA DCF study was not opened.

> A previous `IMPLEMENTATION_GAP_ANALYSIS.md`, `AGENT_HANDOFF.md`, `PROJECT_STATUS.md`, `GIT_MIGRATION_PLAN.md`, and `MIGRATION_SOURCE_MANIFEST.sha256` exist outside this session but were not available. This document was written from the repository itself. Reconcile it with the earlier one if it is provided.

---

## 1. Project inventory

| Path | Kind | Notes |
|---|---|---|
| `docs/IBKR_Master_Plan_v4_4_Merged.md` | Spec | Frozen, authoritative |
| `docs/V4_ENVIRONMENT_AND_ENTITLEMENT_ADDENDUM.md` | Spec addendum | TWS settings, entitlements, verification tasks |
| `docs/00_START_HERE.md`, `docs/handoff/HANDOFF_APPROVALS_PATCH_2026-12-19.md` | Guides | Entry point and approvals log |
| `diagnostics/ibkr_api_capability_audit/ibkr_api_capability_audit.py` | Script, 679 lines | Read-only capability audit (client ID 21). Entry point: `main()` |
| `diagnostics/ibkr_generic_filters_test/ibkr_generic_filters_test.py` | Script, 661 lines | Read-only scanner filter test (client ID 23). Entry point: `main()` |
| `diagnostics/*/README.md`, `run_audit.bat`, `run_test.bat`, `requirements.txt` | Docs and launchers | |
| `evidence/2026-12-16_capability_audit/` (8 files) | Raw output | Immutable |
| `evidence/2026-12-16_generic_filter_test/` (4 files) | Raw output | Immutable |
| `SHA256SUMS` | Integrity list | Covers every tracked file |

There is **no application package, no configuration module, no tests, no CI, and no Track B (valuation/scoring) code**. The project today consists of two diagnostic scripts, their evidence, and documentation.

## 2. Findings

### 2.1 What works (supported by evidence)

- Both scripts ran against TWS Paper on 2026-12-16 and produced the outputs in `evidence/`.
- **No order functionality.** A scan of all tracked files for `placeOrder`, `cancelOrder`, `reqGlobalCancel`, `exerciseOptions`, and live ports found one hit: a docstring in the audit script stating that it contains no `placeOrder` call. No order code exists.
- Account identifiers are masked: the audit stores only the account count and a two-character prefix. No account number or user name was found in any tracked file.
- Scanner subscriptions and historical requests are cancelled after use; timeouts exist for every step.
- Raw XML is saved. The filter test uses a no-filter baseline at the start and end of the run and records errors per test.
- The audit's `error()` handles both the older and newer `ibapi` callback signatures.

### 2.2 Gaps against the Master Plan

| # | Phase | Gap | Evidence / location |
|---|---|---|---|
| G1 | 1 | **No Paper-only guard.** Host and port are free inputs (`--host`/`--port` in the audit; `IBKR_HOST`/`IBKR_PORT` in the filter test). Port `7496` or a non-local host would be accepted. Plan rule 3 requires refusing them | audit `parse_args()`; filter test lines 35–37 |
| G2 | 1 | **Errors are classified by code only**, using small fixed "informational" sets (audit `{2104,2106,2107,2108,2158,2119,2152}`; filter test `{2104,2106,2107,2108,2158}`). The two meanings of error 162 and error 366 are not distinguished by message text (plan 5.4-1) | audit `error()`; filter test `error()` |
| G3 | 1 | **Filter-test `error()` accepts only one signature** `(reqId, errorCode, errorString, advancedOrderRejectJson)`. With a newer `ibapi` that adds an `errorTime` argument it would likely mis-assign fields. Not tested | filter test `error()` |
| G4 | 1 | **Hard-coded request IDs** (audit 5001–5004; filter test counter from 8100) and fixed sleeps instead of a request-ID manager and rate limiter | both scripts |
| G5 | 1 | **No central configuration** and no client-ID registry; settings are split between argparse defaults and environment variables | both scripts |
| G6 | 1 | **No environment attestation record and no TWS/server version capture** (the addendum's `environment_attestation.json`) | addendum 3, 5.1 |
| G7 | 1 | **Reproducibility:** `requirements.txt` has only comments and pins nothing; `run_audit.bat` hard-codes `C:\Program Files\Python313\python.exe` while the plan records the runs as Python 3.12.6 with `ibapi` 9.81.1.post1; `run_test.bat` uses whatever `python` is on PATH | launchers, `requirements.txt` |
| G8 | 2 | **No capability registry module.** The filter test parses the XML into a summary, but nothing separates the `STK`, global-API, and UI lists into a reusable registry with the plan's capability labels, or compares snapshots | filter test `parse_scanner_xml()` |
| G9 | 3 | **Filter validation is partial.** Done: baseline controls, single filters, combined request, restricted-filter probes. Missing: threshold ladders, boundary inclusivity, leave-one-out ablation, `stockType` validation through contract details, `industryLike`, `marketCapBelow1e6`, exchange filter, universe partitioning | filter test `CORE_FILTER_TESTS` |
| G10 | 3 | **Labels differ from the plan's vocabulary** (`OUTPUT_CHANGED_FILTER_MAY_HAVE_APPLIED`, `INCONCLUSIVE`, …); a mapping to `LIKELY_APPLIED` etc. is needed | CSV column `baseline_assessment` |
| G11 | 4 | **Market data test is snapshot-only** (`reqMktData(..., "", True, False, [])`) with delayed type 3 as default; no streaming test; no live/frozen comparison; historical default `1 Y` (plan: `2 Y`); no pacing handling; volume unit unproven | audit `test_market_data()`, `parse_args()` |
| G12 | 5 | No availability matrix. The scripts correctly send no fundamentals request | — |
| G13 | 6 | No candidate output schema, research package, Data Coverage indicator, or manual-review checklist; outputs are diagnostic only | — |
| G14 | 7 | **No unit tests, safety test, README for the project as a whole (only for the diagnostics), or test report** | — |

### 2.3 Duplicated or overlapping code

- `utc_now()`, the "informational error" handling, the XML saving, and scanner-subscription handling are implemented separately in both scripts with small differences.
- Both scripts save the same `scanner_parameters.xml` (identical bytes; confirmed by hash). This duplication is evidence, not a defect.

### 2.4 Unsafe settings

- None in the code (no order path). The risk is G1: an unguarded port.
- The addendum records that TWS API log files and "market data in API log" are enabled. Those logs can contain account identifiers, so `.gitignore` excludes `*.log` and `api.*.log`.

### 2.5 Untested assumptions (all `UNRESOLVED` until tested)

Market-cap unit, average-dollar-volume and price filter effect; boundary inclusivity; `stockType` values; CORP versus ADR/REIT boundary (TSM removed, ASML present); snapshot versus streaming behaviour; volume unit (shares or lots) for historical bars; which Python version produced the recorded runs; TWS/Gateway version; Reuters entitlement; paper-account inheritance of live-account subscriptions.

### 2.6 Separation from other projects

The NVDA DCF study is a separate project. It is not in this repository, was not opened for this review, and nothing from it is used.

### 2.7 Track B

No valuation, scoring, risk, or journal code exists. Track B stays blocked (Option A; methodology approval required).

## 3. Evidence integrity

All evidence files recorded in the Master Plan's Evidence Register match their recorded SHA-256 prefixes (CSV full hash included). The two copies of `scanner_parameters.xml` are byte-identical. `SHA256SUMS` was regenerated for this commit; check with `sha256sum -c SHA256SUMS`.

Not verified here: the 28 Drive hashes against `MIGRATION_SOURCE_MANIFEST.sha256` (manifest not provided).

## 4. Proposed file-level changes (for approval; nothing implemented)

**Phase 1 — secure Paper connection** (touches new files only; the two diagnostic scripts and `evidence/` stay unchanged):

| New path | Purpose | Closes |
|---|---|---|
| `src/ibkr_value/config.py` | One configuration source; Paper defaults; configurable client IDs | G5 |
| `src/ibkr_value/guards.py` | Refuse non-`PAPER`, port other than `7497`, non-local host; never fall back to `7496` | G1 |
| `src/ibkr_value/errors.py` | Classify by code **and** message text; both meanings of 162; 366 | G2, G3 |
| `src/ibkr_value/connection.py`, `request_ids.py` | Shared connection, request-ID manager, rate limiter, clean disconnect | G4 |
| `src/ibkr_value/diagnostics.py`, `attestation.py` | Server version, market-data type, `environment_attestation.json` | G6 |
| `tests/` | Unit tests with a mocked IBKR (no TWS needed), including Live-port rejection | G14 |
| `scripts/safety_scan.py` | Order-call and live-port scan, run at each phase end | G14 |
| `requirements.txt` (pinned), `README.md` update | Reproducible setup; one documented Python version | G7 |

Later phases follow the Master Plan (registry in Phase 2; ladders, boundaries, ablation, `stockType`, partitioning in Phase 3; streaming and volume-unit proof in Phase 4; availability matrix in Phase 5; outputs and research package in Phase 6; tests and handover in Phase 7).

**Dependencies:** a decision on the Python version and the `ibapi` version to pin; TWS/Gateway version (to be recorded).

## 5. Risks

- Running any API test concurrently with another agent or process (client-ID collision, pacing).
- Changing the diagnostic scripts would blur their value as evidence; the plan avoids this by adding new modules instead.
- Repository layout is provisional until `GIT_MIGRATION_PLAN.md` is reviewed.

## 6. Blockers and questions for the owner

1. **Accept Phase 0?** If yes, state explicitly whether **Phase 1 is authorized**.
2. Which Python version is the standard (3.12.6 recorded in the evidence; 3.13 in `run_audit.bat`)?
3. Which `ibapi` version to pin (9.81.1.post1 recorded)?
4. Please provide `GIT_MIGRATION_PLAN.md`, `MIGRATION_SOURCE_MANIFEST.sha256`, and the earlier handoff/status/gap-analysis files so this layout and the 28-hash check can be reconciled.
5. Open decisions from the plan (still yours): average-dollar-volume window and price definition; ADR/REIT inclusion; whether to keep the optional six-month signal.
