# IBKR Environment and Entitlement Addendum (Master Plan v4.4)

**Companion to:** `IBKR_Master_Plan_v4_4_Merged.md` (the frozen master plan; earlier review notes that say "v4.3" refer to this same plan line)
**Date:** 17 December 2026
**Type:** Evidence Addendum. It adds documentation only. It does **not** change the investment strategy, filter criteria, thresholds, phase order, the Option A data policy, or any frozen content of the master plan.

---

## 1. Authority and reading rule

1. Any AI or engineer implementing the project reads **both** files together: the Master Plan v4.4 and this addendum.
2. The Master Plan governs scope, strategy, filters, phases, and rules. This addendum records **environment facts, entitlement evidence, and verification tasks**.
3. If the two conflict, the Master Plan prevails. The addendum may add recording and verification steps, never loosen a Master Plan rule.
4. Every item below carries a status from the Master Plan vocabulary (`UNRESOLVED`, `DISABLED_BY_IBKR`, and so on) plus the label `UNVERIFIED` where the cause is only suspected. A suspected cause is never recorded as a result.

---

## 2. Rule: the program never changes TWS settings

- The program must **not** change TWS/Gateway or Account Management settings, subscriptions, or entitlements.
- It reads what the API legitimately returns (for example server version, connection time, market-data type received, error codes and messages) and records those values with their source.
- Every other setting is recorded as a **Manual Attestation**: the user states the value, the date, and the source. The program does not claim to have detected it unless it has technical evidence from an API response.
- When an attested setting changes, record the change date and re-run the tests that depend on it (see section 4).
- The AI never subscribes to, cancels, or purchases any data service, and never asks the user to do so as part of a test.

---

## 3. Environment snapshot (Manual Attestation)

Source: user-supplied screenshots of TWS *Configuration → API → Settings*, *API → Precautions*, *Features → Fundamental Analysis*, and IBKR Account Management, all 17 December 2026. The Settings screenshots are cut off at the bottom; settings below the visible rows are not recorded. A later Settings screenshot shows two logging options changed from the earlier one (see the log-file row).

### 3.1 TWS API settings

| Setting | Recorded value | Why it matters |
|---|---|---|
| Read-Only API | Enabled | Meets the Master Plan's manual attestation for Phase 1 |
| Socket port | 7497 | Matches the Paper-only guard |
| Enable ActiveX and Socket Clients | Enabled | API connections are accepted |
| Auto-fallback to delayed market data when real-time is unavailable | Enabled | Explains why the capability audit received market-data type 3 (delayed) |
| Send market data in lots for US stocks for dual-mode API clients | Disabled | Can change how volume values are delivered |
| Send volumes in lots from all market data sources for US stocks | Disabled | Same; its effect on historical bars is not established |
| Master API client ID | Blank | No master client configured |
| Timeout to send bulk data to API | 30 | Context for slow responses |
| Reject messages above maximum allowed message rate | Disabled | Pacing is not enforced by TWS; the program's own rate limiter must handle it |
| Historical data range reported to the API | Requested Window | Context for historical-bar behaviour |
| Logging level | Error | Level of detail in the TWS log |
| Create API message log file; Include market data in API log file | **Enabled** in the later screenshot (both were Disabled in the earlier one; the change is recorded here) | API logs may contain account identifiers and market data. Use them to diagnose Phase 1 and Phase 4, and keep them out of source control and reports (section 6) |
| API Precautions: all eight "Bypass … for API Orders" options | All unchecked | No order precaution is bypassed. This is only an extra safeguard; Read-Only API and the Master Plan's no-order rule remain the controls |
| Download open orders on connection; Maintain and resubmit orders | Enabled | Order-related defaults. Read-Only API and the Master Plan's no-order rule still govern; no code path uses them |

The Paper account identifier is deliberately **not** recorded here (Master Plan rule 8).

### 3.2 Market-data entitlement evidence (Account Management)

| Item | Observation |
|---|---|
| Visible subscriptions | CME CF Real-Time Crypto Indices; PAXOS IBLLC-US not USA; US Mutual Funds (NP, L1); **US Real-Time Non Consolidated Streaming Quotes**; Alternative European Equities (L1); European Mutual Funds; Korea Equities Bundle (NP, L2); IDEALPRO FX; US and EU Bond Quotes (L1). All show "Fee Waived" |
| Consolidated US equity bundle | **Not visible** in the captured part of the list |
| Market Data API Acknowledgement | Enabled; form signed 2026-11-27 |
| Market-data subscriber status | Non-Professional |
| Reuters Fundamentals | Not visible in the captured part; the user later reported it was not found among the subscriptions |
| Account shown | A live-account page (identifier starts with `U`). The API connects to the Paper account (identifier starts with `DU`) |

The screenshot is truncated at the bottom, so the absence of an item is not proof it does not exist; see the open items in section 4.

### 3.3 TWS Feature Selector (Fundamental Analysis)

| Observation | Meaning |
|---|---|
| *Features → Fundamental Analysis* lists only **Earnings Estimate** and **SEC Filings**; both are unchecked | The Feature Selector controls which TWS features appear in the interface. It does not show what the account is subscribed to |
| No Reuters or Fundamentals Explorer entry appears in that list | Not evidence either way: it is not established whether the selector would list such a tool without a subscription. The `REUTFUND` item in section 4.1 keeps its `UNVERIFIED` status |

---

## 4. Observations, hypotheses, and verification

Nothing here replaces an earlier test result. Earlier results keep their recorded status; the hypotheses are added beside them.

| # | Observation | Recorded status | Hypothesis (not a result) | Verification |
|---|---|---|---|---|
| 1 | Capability audit snapshot returned only `market_data_type = 3` and no price fields | `UNRESOLVED` | Auto-fallback explains the delayed type, but not the empty fields. A snapshot may need a subscription; only a non-consolidated US stream is visible | Phase 4: retest during the US regular session, **both** snapshot and streaming (`snapshot=False`); record error codes with message text |
| 2 | Five financial scanner filters returned error 162 "Scanner filter … is disabled" | `DISABLED_BY_IBKR` (tested API route) | Metadata marks them `restricted;f=REUTFUND:15` (vendor `REUTFUND`), so a Reuters Fundamentals entitlement may be involved | See section 4.1 |
| 3 | Subscriptions were viewed on a live-account page, API connects to Paper | `UNVERIFIED` | Paper may or may not inherit the live account's data subscriptions | The user checks the Paper account's market-data sharing setting in Account Management; the exact menu path is not verified here |
| 4 | Both "send in lots" settings are disabled; NVDA historical volumes (mean about 1.04 million) look like lots of 100 | Volume unit `UNRESOLVED` | The settings may not govern historical bars | Phase 4 volume-unit proof against the TWS chart stays mandatory. Record both settings in the run diagnostics |

### 4.1 Reuters Fundamentals entitlement check (optional, manual, no cost)

Record this field beside the five tested filters. Do **not** overwrite their `DISABLED_BY_IBKR (tested API route)` status:

```json
{
  "suspected_entitlement": "REUTFUND",
  "entitlement_status": "UNVERIFIED",
  "entitlement_observation": "No Reuters Fundamentals subscription found by the user in Account Management (screenshot truncated)",
  "validation_required": true,
  "next_action": "In the TWS Market Scanner GUI, try adding one financial filter (P/E). Compare with the API result. Do not subscribe or pay as part of this test."
}
```

How to read the result (start with one P/E filter, not all five):

| TWS GUI result | API result | Conclusion |
|---|---|---|
| Filter locked or asks for a subscription | Error 162 | An entitlement gap is a likely explanation |
| Filter works | Error 162 | A restriction specific to the API route is possible |
| Filter works | Filter works | Retest all five; the earlier `DISABLED_BY_IBKR` status needs revision for this account |
| Filter does not work | Error 162 | Contact IBKR Support about entitlements |

Limits to keep in mind:

- Even if a filter works after a subscription, it only gives ratios for screening. It does not provide financial statements, so DCF, ROIC, and other valuation inputs stay `UNRESOLVED`; Track B remains blocked and Option A stays in force.
- IBKR's TWS API 10.47 release notes removed `reqFundamentalData` and the `FUNDAMENTAL_RATIOS = 47` tick type (Master Plan 5.3). A scanner filter is a separate route, so this check does not reopen those removals.

---

## 5. Hooks into the master plan (non-blocking; phase order unchanged)

| Phase | Addition |
|---|---|
| Phase 1 | Create `environment_attestation.json` (schema in 5.1) with the TWS settings in section 3.1 and the API-returned values (server version, market-data type). Mark unreadable settings `MANUAL_ATTESTATION`. Record the TWS/Gateway version |
| Phase 4 | Retest market data (snapshot and streaming) and record entitlement observations from 3.2 beside the results. Add both volume-lot settings to the volume-unit proof |
| Phase 5 | Offer section 4.1 to the user as an optional manual task. If it is skipped or inconclusive, the status stays `UNVERIFIED` and the phase continues |

All additions are non-blocking: if a check cannot be completed, record `UNRESOLVED` and continue with independent phases.

### 5.1 Attestation record schema

```json
{
  "recorded_at_utc": "2026-12-17T00:00:00Z",
  "setting": "Read-Only API",
  "value": "enabled",
  "source": "TWS Configuration > API > Settings (user screenshot)",
  "evidence_type": "MANUAL_ATTESTATION",
  "attested_by": "user",
  "detectable_by_api": false,
  "applies_to_tests": ["order_safety"]
}
```

`evidence_type` is either `API_RETURNED` (with the callback or message as evidence) or `MANUAL_ATTESTATION`.

---

## 6. Privacy

Do not store account numbers, account holder names, or screenshots containing them in logs, reports, or source control. When sharing screenshots, redact the name and account identifiers; the verification steps do not need them.

---

## 7. What this addendum does not change

- Investment criteria, scanner filters, thresholds, and the optional six-month signal.
- Paper Trading only, port 7497, no order functionality.
- The IBKR-only data policy (Option A).
- Waves, phase order, exit gates, and the frozen Master Plan text.
- Evidence Register hashes and earlier test results.
