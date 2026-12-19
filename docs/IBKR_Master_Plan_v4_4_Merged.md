# IBKR Value Investing System — Master Plan v4.4 (Merged)

**Merges:** `Sector_Value_Plan_v3_1_IBKR_Python.md` (design plan, Arabic), `IBKR_Value_Investing_System_V3_AI_Execution_Plan_REVIEWED_v2_1_.md` (AI execution brief), and `IBKR_V3_Master_Roadmap_and_Subplans.md` (delivery waves, subplans, exit gates).
**Date:** 17 December 2026 · **Status:** authoritative execution version (supersedes v4.1, v4.2, and v4.3; frozen — change only on explicit user request) · **Environment:** Windows, Python, IBKR TWS Paper Trading · **Execution:** manual only

**Authority:** Master Plan v4.4 is the authoritative specification. Older plans, roadmaps, and reviews are reference material only. In case of conflict, v4.4 takes precedence.

**Naming:** the project is called "IBKR Value Investing System". It was labelled "V3" in earlier plans; that label is retired. The only version number in force is **v4.4**, the version of this plan. Companion files use the same version: `IBKR_Master_Plan_v4_4_Merged.md` (this plan) and `V4_ENVIRONMENT_AND_ENTITLEMENT_ADDENDUM.md` (the addendum). Earlier file names that contain "V3" or "v3" are historical references and keep their original names.

---

## ملخص تنفيذي (بالعربي)

- **الهدف:** نظام بحث وفرز (Scanner + بيانات سوق + تقارير قابلة للتدقيق) لاكتشاف شركات Mid/Large-Cap أمريكية في 4 قطاعات (Technology, Cybersecurity, Energy, Metals & Mining) لمراجعة يدوية. لا أوامر تداول إطلاقاً.
- **ما أثبتته الاختبارات:** الاتصال والـScanner والـContract Details والبيانات التاريخية تعمل. فلاتر CORP وEMA 200 وأداء 6 شهور وقيمة سوقية **تغيّر النتائج** (LIKELY_APPLIED) لكن لم تُثبت بقيم كل سهم. فلتر السعر والسيولة **غير حاسم** (INCONCLUSIVE). فلاتر P/E وP/B والهوامش والنمو وROI **معطلة من IBKR** (خطأ 162) على مسار API. بيانات السوق اللحظية **لم تُحسم**. البيانات المالية: وثائق IBKR تقول إنها غير متاحة عبر مسار TWS API، لكن هذا **غير مختبر بطلب فعلي**، وإصدار API 10.47 أزال رسمياً `reqFundamentalData` وTick `FUNDAMENTAL_RATIOS = 47`. أما Generic Tick 258 فغير مدرج في صفحات IBKR الرسمية الحالية، فيبقى `UNRESOLVED` **ولا يُنفَّذ له اختبار**.
- **الأثر:** المسار A (الاكتشاف والتحليل السعري والتقارير) يُنفَّذ الآن. المسار B (التقييم والـScoring الكامل) **موقوف** وفق قرار Option A المعتمد، ولا يُفتح إلا بتعديل سياسة البيانات (Option B أو C) بموافقتك الكتابية (القسم 9)، ولا يخترع الـAI منهجية تقييم من عنده.
- **CORP ≠ COMMON:** فلتر Scanner `inc:CORP` تصنيف على مستوى الـScanner (القيم المتاحة: CORP وADR وETF وETN وREIT وCEF وETMF، ولا توجد قيمة COMMON). دليل "سهم عادي" يأتي من `ContractDetails.stockType`.
- **قرار البيانات الحالي:** Option A (IBKR فقط) هو القرار المعتمد. B وC لا يطبقهما الـAI إلا بطلب وموافقة صريحة منك.
- **من الـRoadmap (v4.1):** تقسيم العمل لـ4 Waves وخرائط Exit Gates لكل مرحلة (6.0)، وبروتوكول تنفيذ "مرحلة واحدة كل مرة بعد موافقتك" (8.4)، وحزمة بحث لكل مرشح مع Checklist للمراجعة اليدوية (Phase 6)، وقواعد جديدة: عدم تغيير العتبات بصمت، ومشروع NVIDIA DCF منفصل، ولا Score مركّب بدون موافقة.
- **الجديد في هذه النسخة:** تقسيم Universe لتجاوز حد 50 نتيجة، واختبار `industryLike` للقطاع، وإثبات وحدة Volume، وتمييز معنيين لخطأ 162، واختبارات العتبات والـAblation، وقسم Evidence Register بمراجع الداتا.

---

## 1. Role, objective and scope

Act as a senior Python engineer and IBKR TWS API integration specialist. Continue the existing **IBKR Value Investing System** project: inspect the current files first, preserve what works, and do not rebuild working components.

Goal: a reliable, Windows-based, **IBKR-only, paper-trading-first** scanner and research workflow that finds mid-/large-cap US equity candidates for **manual** value-investing review in Technology, Cybersecurity, Energy, and Metals & Mining. It never places, modifies, or cancels orders. Scanner ranking is candidate prioritisation, not a recommendation.

### 1.1 Two tracks

| Track | Content | Status |
|---|---|---|
| **A — Discovery & research (implement now)** | Connection safety, capability registry, filter validation, universe partitioning, contract classification, market/historical data enrichment, audit reports | Active: Phases 0–7. Phase 5 belongs to Track A and only assesses IBKR financial-data availability and records Gate G1; Track B valuation stays blocked |
| **B — Valuation & portfolio (blocked)** | Financial analysis, sector valuation models, scoring, risk limits, journal, dashboard | Blocked by **Gate G1** (Section 9). Design kept in Appendix A. Do not implement or invent methodology without an approved decision and real inputs |

If part of Track B already exists in the project, inspect and preserve it; list it in the gap analysis as an open requirement. Do not extend it.

---

## 2. Non-negotiable rules

1. **IBKR-only company and financial inputs.** Do not substitute SEC filings, investor-relations pages, Yahoo Finance/yfinance, other brokers, or other vendors, and never use external data to fill a missing IBKR field. External sources may appear only as clearly labelled reference when the user explicitly asks. (Changing this rule is a user decision under Gate G1.)
2. **Missing data stays missing.** Use `UNRESOLVED` when a specific route was not tested or the evidence is insufficient; `NOT_AVAILABLE` when IBKR documentation or an explicit IBKR response says the field is not provided through that specific route; `DISABLED_BY_IBKR` when IBKR explicitly refuses the request (e.g. error 162). A refusal or absence on one route never generalises to every IBKR service: disabled P/E and P/B **scanner filters** do not prove P/E and P/B data are unavailable elsewhere in IBKR. Cite the IBKR document (URL) and the date it was consulted whenever a status rests on documentation. Record the field, the attempted IBKR method, date/time, error/result, and next validation step. Never estimate, backfill, or treat missing as zero.
3. **Paper Trading only.** Default `127.0.0.1:7497`. Never fall back silently to live port `7496`. If the environment is not explicitly `PAPER` or the port is not `7497`, stop safely and report.
4. **No order functionality.** No `placeOrder`, `cancelOrder`, or any order-transmission path; no auto-buy/sell; no position sizing that triggers orders. Enable **Read-Only API** in TWS as an extra layer; it does not replace code review and the safety test in Phase 7.
5. **Manual decisions.** Rankings are not buy/sell advice.
6. **No unsupported-filter assumptions.** A tag in a global XML list does not prove support for the US Stocks scanner. Validate against the `STK` instrument's filter list **and** runtime behaviour.
7. **Evidence-based labels.** Never mark a filter `CONFIRMED` only because a request returned 50 rows or because the result list changed (labels in 2.1).
8. Keep credentials and account details out of source control and logs. No account number is needed for scanner operation.
9. **No silent changes.** Do not silently change investment thresholds, scanner behaviour, scan codes, or valuation methodology. Diagnostic stress tests are not approved changes.
10. **Separate projects.** The NVIDIA DCF workbook/project is not part of this project. Do not copy its template, methodology, or numbers into this project without explicit approval.
11. **No opaque scores.** Any ranking or scoring formula requires a user-approved definition and must show its component values. No composite score and no buy/sell label is produced otherwise.

### 2.1 Two separate status vocabularies

| Vocabulary | Used for | Values |
|---|---|---|
| **Capability labels** | A filter, endpoint, or API feature | `CONFIRMED` (runtime success + independent IBKR evidence that returned securities meet the threshold/classification), `LIKELY_APPLIED` (no error, repeatable material result change, no per-symbol validation), `INCONCLUSIVE`, `DISABLED_BY_IBKR` (explicit disabled/restricted error), `NOT_AVAILABLE`, `UNRESOLVED` |
| **Data-field statuses** | A value stored for a company, and the availability matrix per field and route | `AVAILABLE`, `CALCULATED` (only from valid IBKR inputs; formula and inputs stored), `NOT_AVAILABLE`, `UNRESOLVED`, `STALE`, `INVALID`, `MANUAL_REVIEW`; the availability matrix may also record `DISABLED_BY_IBKR` for a route |

Do not mix them: a filter is never `AVAILABLE`, and a field value is never `LIKELY_APPLIED` or `CONFIRMED`. `UNRESOLVED`, `NOT_AVAILABLE`, and (for a route) `DISABLED_BY_IBKR` appear in both with the same meaning.

---

## 3. Environment and connection baseline

Read existing configuration first and keep everything configurable.

| Setting | Baseline |
|---|---|
| Platform / broker | Windows / Interactive Brokers (IBKR Pro), Paper Trading |
| Host / port | `127.0.0.1` / `7497` (verify in TWS settings; do not assume) |
| Client IDs seen | `12` (scanners), `13` (quotes), `21` (capability audit), `23` (filter test). Make configurable; check against running project scripts before choosing |
| Python / `ibapi` | `3.12.6` / `9.81.1.post1` used in both successful runs. Do not upgrade silently |
| Instrument / location | `STK` / `STK.US.MAJOR` |
| Initial scan code | `MOST_ACTIVE_AVG_USD` |
| Scanner row limit | 50 per scan (IBKR maximum); at most 10 concurrent scanner subscriptions |

Before implementation, verify and record: Python version, `ibapi` version, **TWS/Gateway version (not captured in earlier runs)**, API socket setting, **Read-Only API state (not captured in earlier runs; verified manually in TWS settings — the program must not claim to have detected it unless it has technical evidence)**, and the Paper port. Document any required change and why.

---

## 4. Universe strategy

### 4.1 Core screening criteria (strategy baseline — do not change without approval)

| Criterion | Value | TWS API tag | Notes |
|---|---:|---|---|
| Stock type | common stock | Scanner: `stkTypes=inc:CORP`; contract level: `stockType` | CORP is a scanner category ("Corporation"); the scanner has no COMMON value. Evidence of common stock comes from `ContractDetails.stockType` (Phase 3-C). Production filter unchanged; mandatory in every scan |
| Market cap | > USD 2B | `marketCapAbove1e6=2000` | Unit is **millions** per XML definition (2000 = USD 2B); runtime proof pending. Does not exclude ETFs by itself |
| Average dollar volume | > USD 20M | `avgUsdVolumeAbove=20000000` | USD, not shares. Also recomputed from history after the Volume unit is proven |
| Share price | > USD 5 | `priceAbove=5` | |
| Price vs EMA 200 | −30% to +15% | `lastVsEMAChangeRatio200Above=-30`, `lastVsEMAChangeRatio200Below=15` | Confirm sign, units, boundaries |

Keep `>` as the strategy intent; test whether IBKR treats boundaries as inclusive. Six-month performance (`histPerfRatio6mBelow`) is an **optional** research signal, not part of the mandatory universe.

**Performance modes (optional):** *Wide* = the core criteria. *Strict* = core criteria with EMA 200 upper bound +5% and 6-month performance below −10%. Start with Wide. The +5% bound has not been tested separately (same tag as the EMA 200 bound that was tested).

### 4.2 Sector focus and classification

Use only classifications IBKR returns. `reqContractDetails` for NVDA returned `industry = Technology`, `category = Semiconductors`, `subcategory = Electronic Compo-Semicon`. The scanner XML contains an `industryLike` filter (id `SIC`, `unrestricted`, "Industry, Category, Sub-category", separator `#`) that has **not been tested**. Extract its allowed values from the saved XML; do not invent labels from sector names. Cybersecurity may not exist as a separate IBKR category; if the sector cannot be assigned from IBKR data, mark it `UNRESOLVED` and allow manual review. A company may appear in several profiles: keep one record per `conId` with all sectors seen.

### 4.3 The 50-result limit shapes the whole design

The baseline scan ranks by trading activity, not value. It contains ETFs, leveraged ETFs, and mega-caps; even the combined core request returns mostly very large companies (AAPL, MSFT, META, AMZN, …). **A 50-row response is a capped top-N, not the qualifying universe**, and it will under-represent less-active mid-caps.

Strategy to validate in Phase 3-F: split each sector into several scans by market-cap bands (`marketCapAbove1e6` with `marketCapBelow1e6`), `industryLike`, and more than one scan code; merge and de-duplicate by `conId` (never by symbol; some symbols such as `BRK B` contain a space). Success = more than 50 unique CORP names per sector with a documented, repeatable procedure.

---

## 5. Evidence register (reference data that defines this plan)

All runtime facts below come from these files (SHA-256 prefixes for provenance). The two runs used the **same** `scanner_parameters.xml` snapshot (byte-identical).

| File | Run | SHA-256 (first 16) |
|---|---|---|
| `generic_filter_test.csv` / user copy `generic_filter_test(1).csv` (456 rows × 13 columns: 450 `COMPLETED_WITH_RESULTS`, 6 `ERROR`) | Filter test, 16 Dec 2026, client ID 23 | `d3ddd3e9c56fe0ba` (full: `d3ddd3e9c56fe0ba9dbf260e95ebf0753146e182357e66cc653300e61b397e25`) |
| `filter_metadata.json` | Filter test | `f5494f054dd566c8` |
| `generic_filter_test.json` | Filter test | `6bd178c1bb2c923f` |
| `scanner_parameters.xml` | Both runs (one snapshot) | `82bd52c822ee235e` |
| `audit_summary.json` / `errors.json` | Capability audit, 16 Dec 2026 12:12 UTC, client ID 21 | `6715b8bcc776234b` / `0feb0e83979f51a4` |

The full SHA-256 above was recomputed on the archive copy (match confirmed). A reviewer reported that the user-uploaded `generic_filter_test(1).csv` gives the same hash; it was not uploaded to the session that produced this plan. The XML, JSON, and audit files are treated as the recorded evidence listed here and should be re-checked by the implementer against the real files.

The earlier file `IBKR_Value_Investing_System_V3_AI_Execution_Plan_REVIEWED_v2.md` was not available when this merge was made; only `…REVIEWED_v2_1_.md` was. Re-compare if the v2 file differs.

### 5.1 Scanner-parameter metadata

| Item | Count |
|---|---:|
| Scan codes / location codes | 531 / 156 |
| `STK` (US Stocks) supported filter IDs | 170 |
| Global API `filterList` filter IDs (distinct codes incl. Above/Below) | 334 (626) |
| `uiFilters` filter IDs (distinct codes incl. Above/Below) | 388 (733) |

`audit_summary.json` reports 1282 filter codes because it counts entries across lists with duplicates; use the table above. Counts describe this snapshot only; re-fetch at runtime. Lipper filters (`LIPPER_*`) are `unrestricted` globally but not listed for `STK`; do not send them for `STK.US.MAJOR` unless a fresh metadata snapshot and a runtime test prove support.

### 5.2 Filter runtime results (baseline = 50 symbols, identical in rank and `conId` at start and end of the run)

| Test | Result vs baseline | Capability label | Comment |
|---|---|---|---|
| `stkTypes=inc:CORP` | 17 removed, 17 new | `LIKELY_APPLIED` | Removed names are mostly ETFs/funds (SPY, QQQ, IWM, SOXL, VOO, IVV, SMH, HYG, TLT, GLD, …) **plus TSM**; added names include ASML. The saved XML lists ADR as a separate scanner stock type, consistent with TSM's removal; CORP's treatment of foreign issuers still needs checking |
| `marketCapAbove1e6=2000` | 2 removed (SOXS, SQQQ), 2 new | `LIKELY_APPLIED` (weak) | SPY/QQQ remained, so it does not exclude ETFs; unit and boundary unproven |
| `avgUsdVolumeAbove=20000000` | identical | `INCONCLUSIVE` | Baseline may already satisfy it |
| `priceAbove=5` | identical | `INCONCLUSIVE` | Same reason |
| EMA 200 −30 / +15 | 13 removed, 13 new | `LIKELY_APPLIED` | Units/boundaries unverified |
| `histPerfRatio6mBelow=-10` | 25 removed, 25 new | `LIKELY_APPLIED` | Optional signal |
| Combined core request | 27 removed, 27 new | `LIKELY_APPLIED` | Does not validate each constituent |
| `maxPeRatio`, `maxPrice2Bk`, `operatingMarginTTMAbove`, `revGrowthRate5YAbove`, `returnOnInvestmentTTMAbove` (each and combined) | status `ERROR`, 0 rows | `DISABLED_BY_IBKR` (API path only) | Error 162 "Scanner filter … is disabled"; the CSV's own assessment column says `INCONCLUSIVE`, which is superseded by the explicit error |
| `industryLike`, `marketCapBelow1e6`, exchange filter, boundary inclusivity | not run | `UNRESOLVED` | Phase 3 |

Disabled for the API route does not prove the same filters are unavailable in the TWS GUI; test the GUI separately only if needed.

### 5.3 Capability audit results

| Capability | Result |
|---|---|
| Connection, `nextValidId`, server time | PASSED |
| Scanner parameters | PASSED (XML saved) |
| Scanner (`HOT_BY_VOLUME` 10/10; `MOST_ACTIVE_AVG_USD` 50/50) | PASSED |
| Contract details (NVDA) | PASSED; returns `industry`, `category`, `subcategory` |
| Historical data | PASSED: 251 daily bars, `TRADES`, RTH only, last bar 2026-12-15 |
| Market-data snapshot | **TIMEOUT_OR_ERROR**: only `market_data_type = 3` returned, no price fields, no explicit error code; the run started before the US open, so the cause is `UNRESOLVED` |
| Fundamental data | The audit script recorded `NOT_AVAILABLE_VIA_TWS_API` from IBKR's FAQ (`https://www.interactivebrokers.com/support/faq/content/obtain-fundamental-data-via-tws-28236450`) and sent **no** fundamentals request. IBKR's TWS API 2026 release notes (`https://www.ibkrguides.com/releasenotes/prod-2026.htm`, consulted 2026-12-17) state that API 10.47 removed `reqFundamentalData`, `cancelFundamentalData`, the `fundamentalData` callbacks, and tick type `FUNDAMENTAL_RATIOS = 47`: those routes are `NOT_AVAILABLE` (documentation-based, not tested; do not call them). The installed `ibapi` 9.81.1.post1 predates 10.47, so the client library may still expose the methods; what governs is the TWS/Gateway server version, which must be recorded. Generic tick `258` is **not** listed in IBKR's current Streaming Data table (`https://www.interactivebrokers.com/docs/tws-api/doc/md/streaming-data`, consulted 2026-12-17) nor in the deprecated v9.72+ tick-types page; third-party client documentation lists it. IBKR's release notes do not name 258, so it is neither claimed supported nor unsupported: `UNRESOLVED`, and no test is planned. All other IBKR routes are `UNRESOLVED` |
| Accounts | `audit_summary.json` for this run shows `accounts_reported = 1` (prefix `DU`). An earlier audit value of 0 mentioned in the v2_1 brief is not in the supplied data and did not establish an empty account. Confirm Paper in the TWS session itself |

### 5.4 Observations that affect the design

1. **Error 162 has two meanings.** `API scanner subscription cancelled: 5001` (audit) is informational after a scanner is cancelled; `Scanner filter X is disabled` (filter test) is a real restriction. Error 366 (`No historical data query found`) followed a cancelled historical request. Classify by **code and message text**, not by code alone.
2. **Scanner rows carry no sector, no primary exchange, and no metrics.** `primary_exchange` is empty in scanner results; sector/industry and exchange come from `reqContractDetails`.
3. **Volume unit unproven.** NVDA daily volumes range 0.4–4.6M (mean ≈ 1.04M), far below its usual share volume, which suggests lots of 100, not shares. Not established. Block dollar-volume calculations until proven.
4. **History depth.** 251 bars is the bare minimum for EMA 200; request 2 years.
5. **CSV limits.** The CSV holds symbols, `conId`, exchange, currency, tag values, and outcomes only. No per-symbol market cap, price, dollar volume, EMA, performance, or classification. It proves filter *effect*, not that returned securities meet the thresholds.
---

## 6. Execution phases (Track A)

Work in this order. Do not move to a phase that depends on something unproven.

### 6.0 Waves, roadmap mapping, and exit gates

Work one phase at a time (protocol in 8.4). A phase is finished only when its exit gate is met and the user has accepted it.

**Status:** Wave A active (Phases 0–3). Wave B active (Phases 4–5). Wave C partially blocked: Phase 6 research package runs now, while the valuation engine and scoring stay blocked until the methodology and inputs are approved. Wave D planned (Phase 7).

| Wave | Roadmap subplans | Phases here | Exit gate |
|---|---|---|---|
| **A — Reliable scanner MVP** | 0 | Phase 0 | No code change until the real project is inspected and the gap analysis exists; if the source is missing, report exactly what is missing |
| | 1 | Phase 1 | Paper connection with server time and `nextValidId` diagnostics; safety tests prove Live configuration is rejected |
| | 2 | Phase 2 | Registry clearly separates metadata presence from runtime-confirmed behaviour |
| | 3 | Phase 3 A, B, D (3-E runs after Phase 4) | Every filter has an evidence-based capability label and reproducible output; `CONFIRMED` only after 3-E |
| | 4 | Phase 3 C and the sector part of F | No candidate is labelled a confirmed common stock or sector match without IBKR evidence |
| **B — IBKR data readiness** | 5 | Phase 4, then Phase 3-E | Every displayed value has source, timestamp, data type, and availability status; 3-E then closes the filter labels |
| | 6 | Phase 5 | Every required financial field has a documented status and a known source or next validation action; none fabricated |
| **C — Research and valuation** | 7 | Track B (Section 9, Appendix A) | Not production-ready until the methodology is approved and every input is available or handled as unresolved |
| | 8 | Phase 6 (research package; valuation columns stay `BLOCKED_UNRESOLVED_DATA` until Track B is approved) | A user can see why each candidate appears, what is known, what is missing, and what needs manual judgment |
| **D — Quality and handover** | 9 | Phase 7 | Reproducible setup, test evidence, honest unresolved list, explicit confirmation of Paper-only with no order execution |

### Phase 0 — Inspect and protect the existing project

1. List the repository/folder: sources, configuration, README, test scripts, previous reports. Preserve what works; no competing second implementation; no overwriting user files without a clear reason.
2. The AI workspace may not contain files from earlier chats or Drive. Ask for or locate the actual project folder (or ZIP) before editing. If it is absent, say implementation cannot safely modify the project yet, and produce only the gap analysis.
3. Load the Evidence Register files (Section 5). If `scanner_parameters.xml` or `filter_metadata.json` are missing, fetch a fresh snapshot from Paper TWS and note that the historical comparison artifact was unavailable.
4. Identify working code, broken code, duplicated modules, missing modules, unsafe settings, and untested assumptions. Separate this project's scope from the unrelated NVIDIA DCF workbook/project (rule 10).
5. Write `IMPLEMENTATION_GAP_ANALYSIS.md` **before major code changes**: existing components, gaps, risks, file-level proposed changes, dependencies, and any existing Track B code. Also produce a project inventory and a phased file-change plan.

### Phase 1 — Secure Paper connection and diagnostics

1. One configuration source (module or `.env`). Defaults: host `127.0.0.1`, port `7497`, collision-free configurable client ID.
2. Hard guard: refuse to connect unless the environment is explicitly `PAPER` and the port is `7497`. Reject Live port `7496` and any unrecognised environment value; never fall back silently. Check client-ID collisions against running project scripts.
3. Connection timeout, clean disconnect, callback synchronisation, central request-ID manager, rate limiter, structured error handling. Classify errors by code **and** message (5.4-1).
4. Record in diagnostics: TWS/server version, Python and `ibapi` versions, connection and server time, market-data type, scanner settings. Record the Read-Only API state only as a manual attestation entered by the user (e.g. a config field or checklist item); the program does not claim it detected the setting.
4b. **Connections:** use one shared connection by default. Open additional concurrent connections only if justified, each with a distinct configurable client ID, tracked in a registry of IDs in use so two open connections never share one.
5. Do not request account balances, account numbers, or orders.

### Phase 2 — Live scanner metadata and filter capability registry

1. Call `reqScannerParameters()` and save the exact XML in the run's output folder.
2. Parse the `STK` instrument filter list **separately** from the global API list and the UI list.
3. Build a machine-readable capability registry: tag, instrument/location applicability, source list, access/vendor restriction, runtime test status (Section 2.1 labels), last tested date, observed IBKR error, notes.
4. Exclude Refinitiv-restricted UI probes and Lipper filters from the normal scanner unless current metadata plus a runtime test prove support.
5. Compare the new snapshot with the Evidence Register snapshot and record differences. Never infer current capability from a stale XML.
6. Extract the allowed values of `industryLike` (Sector/Industry/Category) from the XML for Phase 3-F.

**Phase 2 deliverables:** `scanner_parameters.xml`, `filter_metadata.json`, and `IBKR_CAPABILITY_REPORT.md`.

### Phase 3 — Filter and universe validation (priority)

Run tests in isolation before combining. Keep location, scan code, sort, row limit, and time window identical inside each comparison. Save every request, tag value, result, error, and timestamp.

**A. Baseline controls.** Run the no-filter baseline at the start and end; compare ordered symbols **and** `conId`. If it changes materially, mark affected comparisons `INCONCLUSIVE` and rerun in a more stable window. Do not infer a filter is broken because the top 50 did not change, and do not infer it is confirmed because 50 rows came back.

**B. Threshold ladders** (test levels only; production values stay unchanged):

| Filter | Strategy value | Test levels |
|---|---:|---|
| Price | USD 5 | 25, then 100 |
| Average dollar volume | USD 20M | 100M, then 500M |
| Market cap (`marketCapAbove1e6`) | 2000 | 10000, 50000, then a very high value to prove the unit (e.g. 500000 ≈ USD 500B) |
| EMA 200 range | −30 to +15 | −10 to +10, then −5 to +5 |

An empty result at an extreme level is not proof of an invalid filter; read it together with metadata, errors, and the milder levels. Also test **boundary inclusivity** (`>` vs `>=`) with values adjacent to a known symbol's independent IBKR value where available.

**C. Stock-type validation.** Request `stkTypes=inc:CORP` alone and inside the combined request. For every returned contract call `reqContractDetails` and store `secType`, `symbol`, `localSymbol`, `tradingClass`, `primaryExchange`, `longName`, `industry`, `category`, `subcategory`, and other fields. `secType = STK` does not distinguish stocks from ETFs. Request and store the raw `stockType` value from `ContractDetails` (documented in IBKR's ContractDetails reference; confirm the installed `ibapi` version exposes it, and record the raw string without reinterpreting it). Classify each as `COMMON_STOCK_CONFIRMED`, `ETF_OR_FUND`, `OTHER`, or `UNRESOLVED`, with the evidence field.

**CORP is not COMMON.** `stkTypes=inc:CORP` is a scanner-level category ("Corporation"); the saved XML lists the scanner's stock types as CORP, ADR, ETF, ETN, REIT, CEF, and ETMF, with no COMMON value. `ContractDetails.stockType` is a separate contract-level field (common stock is expected to appear as `COMMON`; record the raw value and do not assume it). Use `stockType` as the independent evidence: a contract is `COMMON_STOCK_CONFIRMED` only when its raw `stockType` equals `COMMON`, and report how many CORP-returned contracts do **not** (the CORP/COMMON mismatch count). If `stockType` is absent or ambiguous, fall back to the other rules here. Do not change the production scanner filter automatically. Do **not** assign `COMMON_STOCK_CONFIRMED` based only on `secType = STK` or on the fact that the `stkTypes` scanner filter returned the contract (that would use the filter under test as its own proof). Require independent IBKR contract evidence or a documented manual TWS comparison; otherwise `UNRESOLVED`. Check how CORP treats foreign issuers: TSM's removal is consistent with ADR being a separate scanner type (`inc:ADR`), while ASML appearing under CORP shows the boundary needs checking. As a diagnostic only, run `inc:ADR` and `inc:REIT` separately to quantify what the production CORP filter excludes; whether ADRs (common among foreign Energy, Metals & Mining, and Cybersecurity names) belong in the universe is a user decision (9.2). Compare with an equivalent manual TWS scanner where practical.

**D. Combined request and ablation.** Re-run the original combined request, then remove one filter at a time and compare result sets to find ignored, non-binding, or interacting filters. Optionally compare `MOST_ACTIVE_AVG_USD` with `MOST_ACTIVE_USD`; never treat results from different scan codes as the same universe.

**E. Independent per-symbol validation (execute after Phase 4; keep the label 3-E).** It needs the price and history data that Phase 4 produces. Until then, filters stay `LIKELY_APPLIED` or `INCONCLUSIVE`. For a sample of returned symbols, obtain price and history from IBKR (Phase 4) and check that price, EMA 200 position, and dollar volume satisfy the thresholds. Only with this evidence may a filter become `CONFIRMED`.

**F. Universe partitioning and sector filter.**
- Test `marketCapBelow1e6`, the exchange filter, and `industryLike` with values extracted in Phase 2.
- Build the per-sector scan set (market-cap bands × `industryLike` × scan codes). Verify that a sector yields more than 50 unique `conId`s, de-duplicated, and that the procedure repeats.
- Respect the limit of 10 concurrent scanner subscriptions; cancel each subscription after results arrive.

**Phase 3 deliverables:** `FILTER_VALIDATION_REPORT.md`, raw request/response logs, CSV/JSON results, and a candidate master table with contract evidence and sector status (3-C, 3-F).

### Phase 4 — Market-data and historical-data enrichment

1. **Market data:** test **during the US regular session**, with market-data types 1 (live), 2 (frozen), 3 (delayed), 4 (delayed-frozen), calling `reqMarketDataType` before the request. Test **both** a snapshot (`snapshot=True`) and a streaming request (`snapshot=False`), because the earlier audit used only a snapshot (`reqMktData(..., "", True, False, [])`) and IBKR documents snapshots as intended for accounts with an existing market-data subscription. Record the type actually returned, every field and callback, and every error code **with its message text**. Never label delayed data as live; never fill missing Bid/Ask/Last; if absent, mark fields `UNRESOLVED`.
   - **API entitlement:** having live data in the TWS window does not by itself prove it is delivered through the API. Check the account's market-data/API entitlement in IBKR account settings and record what the error messages say. Do not state which subscription bundle is required unless IBKR's current documentation for this account confirms it.
2. **Volume unit:** prove whether historical `volume` is shares or lots by comparing one known day with the TWS chart or another IBKR view. Until proven, do not compute dollar volume.
   - IBKR documents a multiplier of 100 for US-stock volume ticks in real-time market data (tick 8 and generic tick 165, and RT volume is reported in lots). **Do not automatically apply this multiplier to historical `Bar.volume`.** Real-time and historical volume are validated separately, and each result is recorded on its own.
   - **Non-blocking:** if the unit cannot be established, record `UNRESOLVED` and continue the phases that do not depend on dollar volume.
3. **History:** IBKR historical data only. Request `2 Y` of daily bars for EMA 200 warm-up and 1-year performance. Document bar size, duration, `whatToShow`, `useRTH`, timezone, calculation method. Note the last bar's date (it can be the prior session if run pre-market).
4. Derived technical fields: 6M/1Y performance, EMA 50, EMA 200, average dollar volume, historical volatility, maximum drawdown. Store formulas. If a scanner filter and an independent calculation use different definitions, label the latter `independent approximation`.
   - **Average dollar volume definition must be fixed before it is computed.** Record the averaging window (number of sessions), the price used (e.g. close or the bar `average`/VWAP field), the formula, `useRTH`, and the verified Volume unit multiplier.
   - Do not assume 20 or 30 sessions. The window and price are a user-approved choice (see 9.2). IBKR's own definition behind `avgUsdVolumeAbove` is unknown, so the result stays an `independent approximation` and is never presented as evidence that the scanner filter matches.
5. Handle pacing limits, timeouts, missing bars, duplicate requests, and partial responses.
6. When the data above is available, run Phase 3-E and update `FILTER_VALIDATION_REPORT.md`.

### Phase 5 — Fundamental-data availability and Gate G1

1. Do not add a fundamentals request just because a field name appears in the XML. First verify the supported method, entitlement, and obtain a real successful response.
2. **Fundamental routes — documentation check only (no generic-tick test).** Record, with the IBKR page and the date consulted: `reqFundamentalData`, `cancelFundamentalData`, `fundamentalData` callbacks, and tick type `FUNDAMENTAL_RATIOS = 47` are `NOT_AVAILABLE` because TWS API 10.47 removed them (5.3). Do not call them, even if the installed `ibapi` 9.81.1.post1 still exposes the methods. Generic tick `258` is not listed in IBKR's current Streaming Data table; record it as `UNRESOLVED`, neither supported nor unsupported, and **do not implement a test for it** unless the user explicitly requests a diagnostic later. Record the TWS/Gateway server version, since it governs which routes exist.
3. Default every unavailable metric to `UNRESOLVED` and build the financial-data status matrix (metric, IBKR method actually tested, value, status, error/evidence, last checked). Initial rows: P/E, P/B, Operating Margin TTM, Revenue Growth 5Y, ROI TTM, Revenue, EBIT, Net Income, Cash, Debt, Operating Cash Flow, CapEx, Shares Outstanding, Diluted Shares, SBC.
4. A disabled scanner filter is not proof that every IBKR interface lacks the metric; only a test of the relevant source can show that.
5. Provide a manual-review checklist inside IBKR/TWS. Never auto-fill from the web.
6. Gate G1 is already decided: **Option A is approved** (Section 9.1). Do not ask the user to choose again; reopen the decision only on an explicit user request.

**Phase 5 deliverables:** `DATA_AVAILABILITY_MATRIX.csv` and `.md`, and `FUNDAMENTAL_DATA_CAPABILITY_REPORT.md`. Start with an inventory of the financial fields the intended workflow needs, and re-test the earlier `NOT_AVAILABLE_VIA_TWS_API` finding through a specific, documented request path; do not send speculative requests. Record each field and route as `AVAILABLE`, `NOT_AVAILABLE`, `DISABLED_BY_IBKR`, or `UNRESOLVED` with date, route, and the exact error or result.

### Phase 6 — Candidate output, reporting, audit trail

Per run, write CSV and JSON (source of truth) plus raw XML. SQLite is optional later; it is not required at this stage.

Fields: run ID; UTC and local time; environment, host/port, client ID; instrument, location, scan code, sort, row limit; symbol, `conId`, exchange, primary exchange, currency; classification evidence (sector/industry/category/subcategory); applied filter tags and values; scanner rank and result group; quote values with timestamp and market-data type (only if IBKR returned them); historical details and calculated fields with formulas; for each metric a value plus data-field status plus `currency`, `unit`, `period_type`, `period_end`, `retrieved_at`, `source = IBKR`, `api_method`, `validation_note`; warnings, error codes/messages, request IDs, timeouts; capability label and rationale per filter.

Reports: `README.md` (Windows/PowerShell commands, TWS setup, troubleshooting, safety rules), `IMPLEMENTATION_GAP_ANALYSIS.md`, `IBKR_CAPABILITY_REPORT.md` (optionally also `ibkr_capability_report.xlsx`), `FILTER_VALIDATION_REPORT.md`, `DATA_AVAILABILITY_MATRIX.csv` and `.md`, and timestamped raw output under `output/`.

**Candidate research package and manual-review workflow.** For each candidate combine scanner result, contract classification, sector status, quotes/history, financial-data availability, and (only when Track B is approved) valuation output. Keep factual fields, derived calculations, and subjective assessments in separate columns. Until Track B is approved, valuation columns show `BLOCKED_UNRESOLVED_DATA`; no composite score and no buy/sell label (rule 11). Deliver a candidate research CSV/JSON, a readable per-candidate report or workbook, and a manual-review checklist covering data completeness, business/sector fit, valuation readiness, risks, and unresolved fields. All decisions and order execution stay manual.

Also output a **Data Coverage** indicator per candidate. Show the count of required fields in every status (`AVAILABLE`, `CALCULATED`, `UNRESOLVED`, `NOT_AVAILABLE`, `STALE`, `INVALID`, `MANUAL_REVIEW`) separately, and compute the coverage ratio as (`AVAILABLE` + `CALCULATED`) ÷ required fields, counting `CALCULATED` only when its inputs are valid. With IBKR-only inputs the only computable technical-timing component is price-based; do not present a partial number as a final score or classification.

### Phase 7 — Tests and quality controls

- Unit tests (mocked IBKR; no TWS required): XML parsing, filter registry, threshold/unit conversion, capability-label logic, **error classification by code and message** (both meanings of 162, error 366), CSV/JSON writing, Paper-only guards, `conId`-based de-duplication (including `BRK B`).
- Safety test: search the whole project for `placeOrder`, `cancelOrder`, and any order-sending path; assert none exists; assert dashboards/reports contain no trading buttons.
- Opt-in integration tests against local Paper TWS only: timeouts, clean disconnect, deterministic request order, no order methods.
- Run syntax checks, unit tests, and an integration test when TWS is available. Report tests that could not run; never claim success without output evidence.
- Add unit tests for contract classification as well as the items above. Unit tests must not need a live TWS connection.

**Phase 7 deliverables:** tested source code, updated README (Windows/PowerShell installation, TWS settings, configuration, run commands, troubleshooting, safety limits), a test report, sample real output, preserved timestamped raw XML/JSON/CSV under `output/`, and a final implementation summary with the honest list of unresolved items.
---

## 7. Suggested configuration

One central source; adapt to the existing structure rather than creating duplicates.

```python
HOST = "127.0.0.1"
PORT = 7497                    # Paper Trading only
CLIENT_ID = 23                 # configurable; verify it is free (21, 12, 13 seen elsewhere)
ENVIRONMENT = "PAPER"
INSTRUMENT = "STK"
LOCATION = "STK.US.MAJOR"
SCAN_CODE = "MOST_ACTIVE_AVG_USD"
ROWS_PER_SCAN = 50
MAX_CONCURRENT_SCANS = 10

CORE_FILTERS = {
    "stkTypes": "inc:CORP",
    "marketCapAbove1e6": "2000",          # USD 2B; value in millions
    "avgUsdVolumeAbove": "20000000",      # USD 20M
    "priceAbove": "5",                    # USD 5
    "lastVsEMAChangeRatio200Above": "-30",
    "lastVsEMAChangeRatio200Below": "15",
}
OPTIONAL_FILTERS = {"histPerfRatio6mBelow": "-10"}   # research signal only

HISTORY = {"duration": "2 Y", "bar_size": "1 day", "what_to_show": "TRADES", "use_rth": True}
FOCUS_SECTORS = ["Technology", "Cybersecurity", "Energy", "Metals & Mining"]   # labels come from IBKR data, not invented
```

Do not hard-code unsupported tags as active settings, and add no order-related configuration.

---

## 8. Deliverables, definition of done, execution

### 8.1 Deliverables

1. Concise summary of project structure and changes; list of created/modified files with reasons.
2. Completed code (no pseudocode), README with exact Windows/PowerShell commands.
3. Unit-test results and Paper integration-test results, or the reason they could not run.
4. Sample CSV/JSON from the actual run with no fabricated IBKR values.
5. `IBKR_CAPABILITY_REPORT.md`, `FILTER_VALIDATION_REPORT.md`, `DATA_AVAILABILITY_MATRIX`.
6. List of `UNRESOLVED` fields with the exact next manual IBKR validation action for each.
7. Explicit confirmation that the code has no order placement/cancellation and is locked to Paper by default.

### 8.2 Definition of done (Track A)

- The existing project was inspected and working components preserved.
- Unsafe Live configuration is refused; Paper port `7497` is the default.
- Scanner metadata is fetched at runtime, parsed, and saved; the registry separates `STK`, global, and UI lists.
- Core filters were tested individually with ladders, boundaries, baseline controls, and ablation; each carries a capability label backed by evidence.
- Stock-type results were validated through contract details; unclear cases stay `UNRESOLVED`.
- Disabled financial filters are documented as disabled for the tested route and are not replaced by third-party data.
- Market-data type, the Volume unit, and missing quote fields are represented accurately.
- Per-sector partitioning procedure exists and is documented, or its failure is documented.
- CSV/JSON/XML outputs and reports carry timestamps and errors.
- Unit tests pass; integration results are honest; no order path exists.
- Any valuation or scoring feature exists only if separately approved (Gate G1 and the methodology approval in 9.1) and supported by the required IBKR inputs.

### 8.3 Execution instructions

Start by inspecting the project and the Evidence Register files. Do not ask the user to repeat information in this brief. This document alone is not the codebase: if the project source is absent, do not claim implementation was done; deliver the gap analysis and name the exact files needed. Write the gap analysis before major edits, then implement phases in order, run tests, and report evidence and unresolved items.

### 8.4 AI execution protocol

Give the AI this plan (v4.4, the single authoritative specification), the actual project repository or ZIP, and the evidence files (at minimum the generic-filter CSV, plus `scanner_parameters.xml`, `filter_metadata.json`, and `generic_filter_test.json` when available). Then require it to:

1. Treat v4.4 as authoritative; use older plans or roadmaps, if attached, only as reference. Execute **one phase at a time**, in the listed order, starting with Phase 0 and writing the gap analysis before touching code.
2. At the end of each phase, report files created/modified, tests run, evidence, unresolved items, and whether the exit gate (6.0) was met.
3. Not begin the next phase until the user has reviewed and accepted the current deliverables and exit gate.
4. Never claim a test passed without showing the actual result.
5. If a source file, repository, TWS connection, permission, or IBKR field is unavailable, stop the dependent task, document the blocker, and continue only with independent tasks.
6. Not implement Track B until the user approves the methodology and the Phase 5 availability assessment is complete.

---

## 9. Open decisions (user)

### 9.1 Gate G1 — source of financial inputs (current decision: Option A)

Under IBKR-only inputs the fundamental data needed for ROIC, DCF, EV/FCF, P/E, quality scoring, and valuation are `UNRESOLVED`. **Option A is already approved.** Options B and C are possible future amendments only; the AI must not apply them without the user's written approval:

| Option | Description | Effect |
|---|---|---|
| **A. IBKR-only, strictly — CURRENT APPROVED DECISION** | Rule 1 unchanged | Track A only: discovery, technical analysis, Data Coverage, manual review. No valuation or financial score |
| **B. Manual input** | User enters financial inputs in a CSV/form, tagged `MANUAL_INPUT`; market data stays IBKR | Track B can run on those inputs; requires an explicit change to rule 1 (inputs are not from IBKR) |
| **C. External source** | Allow a documented outside source (e.g. SEC EDGAR) with source, period, and unit recorded | Fundamental change to rule 1 and the field record |

**Recorded decision (17 December 2026): Option A.** Company financial data must come from IBKR only, and missing data stays `UNRESOLVED`/`NOT_AVAILABLE`. Options B and C are possible future amendments that the AI must not apply unless the user explicitly requests and approves them in writing. Phases 0–7 proceed under Option A; Track B remains blocked until explicitly amended and approved.

### 9.1b Track B methodology approval (needed even after G1)

Before any valuation code, write a methodology specification and obtain explicit user approval for: formulas, forecasting assumptions, terminal assumptions, discount-rate method, share-count and dilution treatment, scenarios, and margin-of-safety rules. Confirm every required company input is available from the approved source; if one is missing, block that valuation or mark it incomplete and never substitute a third-party value. Keep formulas, assumptions, source fields, and calculation timestamps auditable. Deliverables: the approved specification first, then (only after approval) the module, test cases, and a valuation report. Do not reuse the NVIDIA DCF template.

### 9.2 Other pending items

- Margin of safety per sector, scoring weights, reject thresholds (dilution, interest coverage), and risk limits are **user decisions**. In `risk_rules.yaml` they stay `null` (not zero, not defaults) until set.
- Whether to keep or drop the optional six-month performance signal in the production scan.
- The average-dollar-volume window (number of sessions) and price definition for the independent calculation (Phase 4).
- Whether ADRs (and REITs) should be added to the universe. The production `inc:CORP` filter excludes them (Phase 3-C diagnostic quantifies the effect). No change is made without the user's approval.
- Whether to test the restricted financial filters in the TWS GUI.

---

## Appendix A — Retained design for Track B (blocked until Gate G1)

Kept so the intent is not lost. **Do not implement without an approved decision and real inputs; do not invent methodology.**

**Layers:** (1) Connection Manager, (2) Stock Discovery, (3) Market Data, (4) Financial Data, (5) Financial Analysis & Quality, (6) Sector Valuation, (7) Scoring & Risk, (8) Reports, Dashboard & Journal. Layers 1–3 and 8 (reports) belong to Track A.

**Financial analysis (layer 5):** ROIC = NOPAT ÷ Invested Capital; Net Debt = Debt − Cash; Net Debt/EBITDA; Interest Coverage = EBIT ÷ Interest; FCF = OCF − CapEx; FCF Margin; Revenue CAGR; share dilution; SBC/Revenue; ΔNWC. A metric is computed only when all inputs share currency, unit, and period; otherwise `UNRESOLVED`. Management quality and moat are `MANUAL_REVIEW`.

**Valuation (layer 6):**

| Sector | Primary tools |
|---|---|
| Technology | DCF, EV/FCF, P/E |
| Cybersecurity | EV/Sales, FCF margin, SBC analysis |
| Energy | Normalised FCF, NAV |
| Metals & Mining | P/NAV, AISC, commodity sensitivity (needs reserve and cost data) |

Bear/Base/Bull scenarios, visible assumptions, sensitivity analysis, terminal growth below discount rate, consistent SBC treatment, `Target Buy Price = Intrinsic Value (Base) × (1 − Margin of Safety)`. If a critical input is `UNRESOLVED`: `Valuation Status = BLOCKED_UNRESOLVED_DATA`.

**Scoring (layer 7) — proposed only, not approved; weights are from V2 and need explicit user approval; any score must show its component values (rule 11):** Quality of Business 30, Financial Strength 20, Valuation 30, Technical Timing 10, Sector & Economic Context 10. Classes: 80+ Excellent, 65–79 Good, 50–64 Average, below 50 Reject, plus governing reject rules and a separate Data Coverage indicator. With current data only Technical Timing is computable, so no class is issued.

**Risk and portfolio:** maximum position and sector weights, minimum cash, drawdown review level, liquidity, currency, concentration; entry/exit rules; Investment Journal separating the system's suggestion from the user's decision. All numeric limits in `risk_rules.yaml`, unset until the user sets them. Dashboard (Streamlit) only after calculations are stable.

---

## Appendix B — Merge decisions (what each source contributed)

| Topic | v3.1 (design plan) | v2_1 (AI brief) | Merged v4.0 |
|---|---|---|---|
| Audience / form | Human design plan, Arabic, 17 sections | AI implementer brief, English, evidence-driven | English operational plan with Arabic summary |
| Scope | Full pipeline including valuation and scoring | Scanner and research only; valuation explicitly undefined | Track A active, Track B blocked and preserved in Appendix A |
| Filter labels | "مُثبت" for CORP, EMA 200, 6M | `LIKELY_APPLIED` etc. | Adopted v2_1 labels; "مُثبت" in v3.1 was too strong |
| Universe > 50 | Partition by market-cap band and `industryLike` | Not covered | Added (Phase 3-F) |
| Sector source | Contract details + `industryLike` | Contract details, do not invent labels | Both |
| Volume unit / 2Y history | Flagged | Not covered | Added (Phase 4) |
| Error 162 | Informational noted | "error 162 handling" | Classify by code and message |
| Threshold ladders, ablation, boundaries | Missing | Present | Adopted |
| Stock-type validation via contract details | Missing | Present | Adopted; added TSM/ASML check |
| Safety | Read-Only API, `placeOrder` search | Paper guard, port 7497 | Both |
| Data statuses and field record | Present | Capability labels only | Two vocabularies kept separate (2.1) |
| Financial inputs decision | Gate G1 | Rule + manual checklist | Gate G1 with options A/B/C |
| Evidence provenance | Not recorded | Named files | Register with SHA-256 prefixes |
| Account value | `accounts_reported = 1` (DU) | refers to an earlier `0` | Data in the supplied audit used; both noted |
| Deliverables / tests | Phase outputs, acceptance table | Reports list, unit and integration tests | Adopted v2_1's list plus `.xlsx` option |
| Storage | SQLite from the start | CSV/JSON | CSV/JSON first, SQLite optional |

---

## Appendix C — Roadmap merge (v4.1)

| Topic | `IBKR_V3_Master_Roadmap_and_Subplans.md` | Merged v4.1 |
|---|---|---|
| Delivery structure | 4 waves, 10 subplans with exit gates | Mapping table and exit gates in 6.0; v4 phase numbering kept |
| Execution protocol | One subplan at a time, user acceptance before the next, stop on blockers | Section 8.4 |
| Scope rules | No silent threshold/methodology changes; NVIDIA DCF separate; no opaque scores | Rules 9–11 |
| Missing-data labels | `UNRESOLVED` or `NOT_AVAILABLE` | Both defined in rule 2 and 2.1 |
| Financial availability labels | `AVAILABLE`, `NOT_AVAILABLE`, `DISABLED_BY_IBKR`, `UNRESOLVED` | Allowed in the availability matrix (2.1, Phase 5) |
| Fundamentals deliverable | `FUNDAMENTAL_DATA_CAPABILITY_REPORT.md` | Added to Phase 5 |
| Valuation approval | Formulas, assumptions, discount rate, dilution, scenarios, margin of safety approved first | 9.1b |
| Research pack | Per-candidate pack with manual-review checklist | Phase 6 |
| Handover | README, test report, sample output, final summary | Phase 7 |
| Client IDs | 12 scanners, 13 quotes, 21 audit, 23 filter test | Section 3 |
| Roadmap lacks (kept from v4) | — | Universe partitioning above 50, `industryLike`, Volume unit, 2-year history, two meanings of error 162, Evidence Register, Gate G1 options |
| Scoring weights | No score without approved definition | Weights in Appendix A marked proposed, not approved |
| Review of v4.1 | Five fixes requested | v4.2: Phase 5 added to Track A (1.1); Option A recorded as current decision (9.1); fundamentals wording limited to the evidence (rule 2, 5.3); Evidence Register hash updated; Common Stock proof rule (Phase 3-C) and average-dollar-volume definition (Phase 4); Data Coverage all statuses; Read-Only API manual attestation; client-ID registry (Phase 1) |
| Review of v4.2 | Five fixes requested | v4.3: Fundamental Ratios test spelled out (`258`, `snapshot=False`, non-blocking); Volume multiplier not auto-applied to historical bars; `stockType` requested explicitly; API market-data entitlement check plus snapshot-versus-streaming retest; Gate G1 not reopened; v4.3 declared authoritative and frozen (superseded by v4.4: the 258 test was removed) |
| Review of v4.3 | Four fixes requested | v4.4: generic tick 258 test removed (IBKR 10.47 removed `reqFundamentalData` and tick 47; 258 is not in current IBKR tables; recorded `UNRESOLVED`, no test); CORP vs COMMON separated (scanner category vs `ContractDetails.stockType`; XML shows no COMMON scanner value); Phase 3-E executes after Phase 4; Gate G1 wording now states Option A is approved |
