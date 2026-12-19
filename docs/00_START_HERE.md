# 00 — START HERE: IBKR Value Investing System (Master Plan v4.4)

**What this is:** a Python scanner and research tool on IBKR TWS **Paper Trading** (port 7497) that finds mid/large-cap US stock candidates in Technology, Cybersecurity, Energy, and Metals & Mining for **manual** review. It never places orders.

**Version naming:** the only version in force is **v4.4** (the master plan's version). The label "V3" from earlier plans is retired. File names that still contain "V3" or "v3" are historical references.

---

## 1. File map

| File / folder | Role |
|---|---|
| `IBKR_Master_Plan_v4_4_Merged.md` | **AUTHORITATIVE, frozen specification.** Wins every conflict |
| `V4_ENVIRONMENT_AND_ENTITLEMENT_ADDENDUM.md` | Environment facts (TWS settings, entitlements) and verification tasks. Never loosens a plan rule |
| `ibkr_generic_filters_test/` | **Evidence.** README, test script, and `output/…/generic_filter_test.csv`, `generic_filter_test.json`, `filter_metadata.json`, `scanner_parameters.xml` |
| `ibkr_api_capability_audit/` | **Evidence.** README, audit script, and `output/…/audit_summary.json`, `errors.json`, `scanner_results.json`, `contract_details_NVDA.json`, `historical_NVDA_daily.csv`, `market_data_NVDA.json` |
| `NVDA_DCF_Detailed_Old_Study.md` | **SEPARATE PROJECT. Do not use.** Its inputs are not documented as coming from IBKR. Importing its methodology or numbers needs the owner's written approval (plan rule 10, section 9.1b). Keep it out of this folder if possible |
| `SKILL.md` (loose copy, if still present) | **Do not use.** Incomplete copy without its `references/` and `scripts/` folders |
| `ibkr-v4-4-builder.skill` | Optional packaged Claude skill (install it where skills are managed; Drive cannot run it) |

`scanner_parameters.xml` is 1.8 MB: do not read it whole; parse only the parts you need.

---

## 2. Key rules (full text in the plan)

- Paper Trading only, port 7497. No order code of any kind.
- Company and financial data from IBKR only (**Option A is approved**). Missing data stays `UNRESOLVED` / `NOT_AVAILABLE` / `DISABLED_BY_IBKR`.
- Never change investment thresholds, invent a valuation, or create a composite score without the owner's written approval. Track B (valuation, scoring) is blocked.
- One phase at a time, starting with **Phase 0 (project audit and `IMPLEMENTATION_GAP_ANALYSIS.md`)**. Stop for approval after each phase. Never claim a test passed without real output.
- Do not write generic tick `258` tests; `CORP` is not `COMMON` (use `ContractDetails.stockType`); keep account numbers and names out of every output.

---

## 3. Open items for the owner

- Is there a real project codebase beyond the two test scripts? If not, Phase 0 reports that no project exists.
- Average-dollar-volume window and price definition.
- Whether ADRs and REITs belong in the universe.
- Reuters Fundamentals entitlement check (optional, manual, no purchase).

---

## 4. Prompt to give any new Claude conversation

```
You are helping me with the "IBKR Value Investing System" project.
Do NOT write any code yet. First read, then confirm your understanding.

SOURCE: my Google Drive folder "Value Investing System"
(folder id 1s-el_kBJcljA-6HvSwvlS9mFFZAM7JzX). If you cannot read Drive,
tell me and I will upload the files.

Start with 00_START_HERE.md (file map and rules), then read:
1. IBKR_Master_Plan_v4_4_Merged.md  (authoritative, frozen)
2. V4_ENVIRONMENT_AND_ENTITLEMENT_ADDENDUM.md
3. The evidence folders listed in 00_START_HERE.md
Do not read scanner_parameters.xml in full.

Do NOT use NVDA_DCF_Detailed_Old_Study.md (separate project) or a loose
SKILL.md. The only version is v4.4; "V3" is a retired label.

Rules: Paper only (port 7497); no order code; IBKR-only data (Option A);
no invented valuation or score; one phase at a time with my approval;
no test claimed as passed without real output.

THEN reply in Egyptian Arabic (code and file names in English) with:
(a) about 10 bullets of what you understood,
(b) the open decisions you see,
(c) what you need from me to start Phase 0 (the real project folder or ZIP,
    if one exists).
Wait for my reply before doing anything else.
```
