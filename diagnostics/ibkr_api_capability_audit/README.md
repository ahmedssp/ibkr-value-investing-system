# IBKR TWS API Capability Audit

This small diagnostic project checks what the **IBKR TWS API** can return from your own TWS session before we design the full Value Investing system.

## What it tests

1. TWS socket connection and API handshake.
2. IBKR server time.
3. Scanner parameter XML (`reqScannerParameters`) and a small US stock scanner request.
4. Contract details for one symbol (default `NVDA`).
5. A delayed market-data snapshot (default market data type `3`).
6. One year of daily historical `TRADES` bars.
7. Saves API errors and returned data into a timestamped output folder.

**It does not submit, modify, or cancel trading orders.** The script has no `placeOrder` call.

## Important fundamental-data limitation

IBKR's current official FAQ states that fundamental company data is **not available through the TWS API**. For that reason, this script does not send a deprecated fundamental-data request and records the limitation in `audit_summary.json`.

Official reference: https://www.interactivebrokers.com/support/faq/content/obtain-fundamental-data-via-tws-28236450

## 1. TWS setup

1. Open **Trader Workstation** and log in to your **Paper Trading** session.
2. Open `Global Configuration -> API -> Settings`.
3. Enable **ActiveX and Socket Clients**.
4. Confirm the socket port is `7497` for the Paper TWS setup used by this project. Check the value shown in your own TWS settings; do not assume it if you changed it.
5. Keep **Read-Only API** enabled.
6. Add `127.0.0.1` to trusted IPs only if your TWS configuration requires it.

## 2. Install the official IBKR Python API

Use the official TWS API distribution from IBKR rather than an unrelated third-party wrapper:

https://www.interactivebrokers.com/campus/ibkr-api-page/twsapi-doc/

For Windows, install the current Stable or Latest TWS API package. In the installed API directory, open the `source\pythonclient` folder and follow the included installation instructions. IBKR's Python API lesson describes running the provided `setup.py` from this folder.

Then verify the package with the same Python interpreter that will run the audit:

```powershell
& "C:\Program Files\Python313\python.exe" -m pip show ibapi
```

If `ibapi` is not found, complete the official installation steps and repeat the check.

## 3. Run the audit

Put this folder anywhere convenient, then run from PowerShell or Command Prompt:

```powershell
cd "C:\path\to\ibkr_api_capability_audit"
& "C:\Program Files\Python313\python.exe" .\ibkr_api_capability_audit.py
```

Defaults:

- Host: `127.0.0.1`
- Port: `7497`
- Client ID: `21`
- Test symbol: `NVDA`
- Scanner: `HOT_BY_VOLUME` (uses it only if TWS advertises it)
- Location: `STK.US.MAJOR` (uses it only if TWS advertises it)
- Market data type: delayed (`3`)
- Historical data: one year of daily bars

If your TWS Paper API port differs, override it:

```powershell
& "C:\Program Files\Python313\python.exe" .\ibkr_api_capability_audit.py --port 7497 --client-id 21 --symbol NVDA
```

To inspect scanner parameters without running a scanner request:

```powershell
& "C:\Program Files\Python313\python.exe" .\ibkr_api_capability_audit.py --no-scanner
```

## 4. Output files

A timestamped folder is created under `output`, containing some or all of:

- `audit_summary.json` — overall result for each test.
- `scanner_parameters.xml` — raw scanner parameter XML from your TWS session.
- `scanner_parameters_summary.json` — extracted scan codes, locations and filter codes.
- `scanner_results.json` — contracts returned by the sample scanner.
- `contract_details_NVDA.json` — contract metadata returned by IBKR.
- `market_data_NVDA.json` — returned quote fields and market-data type.
- `historical_NVDA_daily.csv` — daily historical bars.
- `errors.json` — API messages and errors, including permission and pacing errors.

Do not share account credentials. The report deliberately masks full account identifiers.

## 5. How to interpret the main statuses

- `PASSED`: the tested callback returned data.
- `NO_RESPONSE` / `TIMEOUT_OR_ERROR`: no completed response arrived before timeout; inspect `errors.json` and TWS.
- `NO_QUOTE_FIELDS`: request completed, but no usable quote fields were returned.
- `NO_BARS`: historical request completed without bars.
- `SKIPPED_NO_COMPATIBLE_PARAMETERS`: TWS did not advertise a scanner code/location combination suitable for this test.
- `NOT_AVAILABLE_VIA_TWS_API`: documented IBKR limitation for fundamental company data.

A failed market-data request does not automatically mean the API is broken. It may mean that the account lacks the necessary market-data subscription, the market is closed, the instrument is not eligible for delayed data, or the data request was rejected. Review the error code and message.

## 6. Safety and limitations

- Use Paper Trading for this audit.
- Keep TWS API Read-Only enabled.
- No trading orders are sent by this script.
- The scanner returns contracts, not quote fields; a separate market-data request is needed.
- IBKR documents a maximum of 50 results per scan code and up to 10 active API scans.
- The returned scanner XML may include parameters that are not all available to API scanner subscriptions. Validate selected filters before building the production scanner.
- Market-data and historical-data availability depends on account permissions, subscriptions, pacing limits and TWS settings.
- This is a diagnostic script, not an investment recommendation or trading system.
