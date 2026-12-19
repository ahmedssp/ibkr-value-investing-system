# IBKR Generic Scanner Filter Test — Phase 0.2

Read-only diagnostic for IBKR TWS API. It submits scanner requests only. It does **not** request account values, positions, or submit orders.

## Important correction about the uploaded XML

The `reqScannerParameters` XML has two relevant filter sections:

- `FilterList varName="filterList"`: generic API filter definitions.
- `FilterList varName="uiFilters"`: TWS UI filter definitions.

The script also checks the `US Stocks` instrument's own `<filters>` list. A tag is not treated as a supported US-stock API filter just because it appears somewhere in the XML.

The Lipper filters found with `access=unrestricted` have `LIPPER_*` IDs that are not listed in the `US Stocks` instrument filter list in the supplied XML. They are therefore reported as not applicable to this US-stock scanner and are not sent as stock tests.

P/E, P/B, Operating Margin, Revenue Growth 5Y, and ROI TTM appear as UI filters with Refinitiv entitlement metadata (`restricted;f=REUTFUND:15`). The script probes those separately as experimental tags. A rejection is useful evidence; acceptance still does not prove the filter was actually applied.

## Requirements

- Windows 10/11.
- IBKR TWS open and logged into Paper Trading.
- TWS API socket enabled.
- Paper TWS socket port normally `7497`.
- Python 3.12 or 3.13 with `ibapi` installed.

Check the package:

```powershell
python -m pip show ibapi
```

If missing:

```powershell
python -m pip install ibapi
```

## Run

Open PowerShell in this folder and run:

```powershell
python ibkr_generic_filters_test.py
```

Or double-click `run_test.bat`.

Optional environment overrides:

```powershell
$env:IBKR_HOST="127.0.0.1"
$env:IBKR_PORT="7497"
$env:IBKR_CLIENT_ID="23"
$env:IBKR_LOCATION_CODE="STK.US.MAJOR"
$env:IBKR_SCAN_CODE="MOST_ACTIVE_AVG_USD"
python ibkr_generic_filters_test.py
```

## Tests performed

### Core API filters

- Baseline with no filter tags.
- `stkTypes=inc:CORP`.
- `marketCapAbove1e6=2000` (XML suffix is `*1,000,000`, so 2000 means USD 2bn).
- `avgUsdVolumeAbove=20000000`.
- `priceAbove=5`.
- EMA 200 range: `lastVsEMAChangeRatio200Above=-30`, `lastVsEMAChangeRatio200Below=15`.
- 6-month performance below -10%.
- Combined core universe.

### Experimental financial UI filters

- P/E below 25: `maxPeRatio=25`.
- P/B below 3: `maxPrice2Bk=3`.
- Operating Margin above 5: `operatingMarginTTMAbove=5`.
- Revenue Growth 5Y above 5: `revGrowthRate5YAbove=5`.
- ROI TTM above 10: `returnOnInvestmentTTMAbove=10`.

These five are experimental because their XML definitions are UI/restricted entries, not confirmed generic API stock filters.

## How to interpret results

- `ERROR`: inspect the IBKR error code and message. An unsupported/disabled TagValue is a failed test.
- `TIMEOUT`: inconclusive; no `scannerDataEnd` arrived in time.
- `COMPLETED_EMPTY`: request ended with zero contracts. This is not proof the tag is supported or unsupported.
- `COMPLETED_WITH_RESULTS`: IBKR returned contracts, but that alone does not prove every filter was applied.
- `baseline_comparison.assessment=OUTPUT_CHANGED_FILTER_MAY_HAVE_APPLIED`: result symbols changed versus baseline; this is suggestive, not conclusive.
- `NO_OBSERVABLE_DIFFERENCE_IN_TOP_RESULTS`: the 50-result sample did not change; the filter may be ignored or all baseline results may pass.

The script repeats the baseline at the end to estimate natural scanner-result drift. If the baseline changes, interpret other set comparisons more cautiously.

## Output

Creates a timestamped folder under `output/` containing:

- `scanner_parameters.xml` — live XML from this TWS session.
- `filter_metadata.json` — classification of API/UI filters and instrument compatibility.
- `generic_filter_test.json` — full test report.
- `generic_filter_test.csv` — flattened contract results.

The scanner returns contracts only, not actual financial metric values. It is limited to 50 results per scan request and 10 active API scanner subscriptions. This script runs one scanner request at a time.

Do not share account IDs, passwords, or private API logs. No account identifiers are collected by this script.
