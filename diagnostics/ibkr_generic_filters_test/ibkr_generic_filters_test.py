"""IBKR TWS API scanner filter capability test (read-only; no orders).

Tests filters against the US Stocks instrument using the live scanner-parameter
XML returned by the connected TWS session. It separates:
  1) Generic API FilterList filters that are also listed for US Stocks.
  2) UI-only / restricted Refinitiv filters, probed experimentally.
  3) Lipper filters that exist in the API FilterList but are not listed for the
     US Stocks instrument; these are reported as excluded, not mis-tested as
     stock filters.

A successful scanner response does NOT prove a filter was applied. Results
must be compared with the baseline and, ideally, reproduced in TWS Advanced
Market Scanner. Scanner results contain contracts only, not financial values.
"""
from __future__ import annotations

import csv
import json
import logging
import os
import threading
import time
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ibapi.client import EClient
from ibapi.wrapper import EWrapper
from ibapi.scanner import ScannerSubscription
from ibapi.tag_value import TagValue


HOST = os.getenv("IBKR_HOST", "127.0.0.1")
PORT = int(os.getenv("IBKR_PORT", "7497"))
CLIENT_ID = int(os.getenv("IBKR_CLIENT_ID", "23"))
INSTRUMENT = "STK"
LOCATION_CODE = os.getenv("IBKR_LOCATION_CODE", "STK.US.MAJOR")
SCAN_CODE = os.getenv("IBKR_SCAN_CODE", "MOST_ACTIVE_AVG_USD")
ROWS_PER_SCAN = 50
HANDSHAKE_TIMEOUT_SECONDS = 15
PARAMETERS_TIMEOUT_SECONDS = 30
SCAN_TIMEOUT_SECONDS = 20
PAUSE_BETWEEN_SCANS_SECONDS = 2.5
OUTPUT_ROOT = Path("output")

# Generic API filters: each tag below is declared in the API FilterList and
# the corresponding filter ID is included in the US Stocks instrument list in
# the uploaded reqScannerParameters XML. Values use the units shown by XML.
CORE_FILTER_TESTS: list[tuple[str, list[tuple[str, str]]]] = [
    ("baseline_no_filters", []),
    ("stock_type_corp", [("stkTypes", "inc:CORP")]),
    # XML suffix is *1,000,000; 2000 therefore represents USD 2 billion.
    ("market_cap_min_2bn", [("marketCapAbove1e6", "2000")]),
    ("average_dollar_volume_min_20m", [("avgUsdVolumeAbove", "20000000")]),
    ("price_min_5", [("priceAbove", "5")]),
    (
        "ema200_range_minus30_to_plus15",
        [
            ("lastVsEMAChangeRatio200Above", "-30"),
            ("lastVsEMAChangeRatio200Below", "15"),
        ],
    ),
    ("six_month_performance_below_minus10", [("histPerfRatio6mBelow", "-10")]),
    (
        "combined_core_universe",
        [
            ("stkTypes", "inc:CORP"),
            ("marketCapAbove1e6", "2000"),
            ("avgUsdVolumeAbove", "20000000"),
            ("priceAbove", "5"),
            ("lastVsEMAChangeRatio200Above", "-30"),
            ("lastVsEMAChangeRatio200Below", "15"),
        ],
    ),
]

# Experimental stock-fundamental probes. These tags are defined in the XML
# uiFilters with Refinitiv entitlement metadata (REUTFUND:15), not as ordinary
# unrestricted API FilterList tags. They are tested separately to discover
# whether this TWS/API session accepts them. Do not assume access or entitlement.
UI_RESTRICTED_FINANCIAL_PROBES: list[tuple[str, list[tuple[str, str]]]] = [
    ("ui_probe_pe_below_25", [("maxPeRatio", "25")]),
    ("ui_probe_pb_below_3", [("maxPrice2Bk", "3")]),
    ("ui_probe_operating_margin_above_5", [("operatingMarginTTMAbove", "5")]),
    ("ui_probe_revenue_growth_5y_above_5", [("revGrowthRate5YAbove", "5")]),
    ("ui_probe_roi_ttm_above_10", [("returnOnInvestmentTTMAbove", "10")]),
]

# These Lipper tags exist as unrestricted entries in the global API FilterList,
# but their LIPPER_* filter IDs are not listed in the US Stocks instrument's
# supported-filter list in the supplied XML. We record them as not applicable
# to this stock scanner rather than treating them as available stock filters.
LIPPER_NOT_FOR_US_STOCKS = [
    ("lipper_pe_below_25", "lipperPrice2EarningsRatioBelow", "LIPPER_PRICE_2_EARNINGS"),
    ("lipper_pb_below_3", "lipperPrice2BookRatioBelow", "LIPPER_PRICE_2_BOOK"),
    ("lipper_interest_coverage_above_4", "lipperEBIT2InterestAbove", "LIPPER_EBIT_2_INT"),
    ("lipper_sales_growth_5y_above_5", "lipperSalesGrowth5yrAbove", "LIPPER_SALES_GRWTH_5YR"),
    ("lipper_roE_3y_above_12", "lipperReturnOnEquity3yrAbove", "LIPPER_ROE_3YR"),
    ("lipper_roi_3y_above_12", "lipperReturnOnInvestment3yrAbove", "LIPPER_ROI_3YR"),
    ("lipper_debt_equity_below_1", "lipperTotalDebt2TotalEquityBelow", "LIPPER_TOT_DEBT_2_TOT_EQ"),
]

INFO_ERROR_CODES = {2104, 2106, 2107, 2108, 2158}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def xml_filter_map(filter_list: ET.Element | None) -> dict[str, dict[str, Any]]:
    """Map generic filter TagValue codes to their XML metadata."""
    result: dict[str, dict[str, Any]] = {}
    if filter_list is None:
        return result
    for filter_element in list(filter_list):
        filter_id = filter_element.findtext("id") or ""
        access = filter_element.findtext("access") or "unspecified"
        category = filter_element.findtext("category") or ""
        vendor = filter_element.findtext("vendor") or ""
        for abstract_field in filter_element.findall(".//AbstractField"):
            code = abstract_field.findtext("code")
            if not code:
                continue
            result[code] = {
                "filter_id": filter_id,
                "access": access,
                "category": category,
                "vendor": vendor,
                "display_name": abstract_field.findtext("displayName") or "",
                "field_var_name": abstract_field.attrib.get("varName", ""),
            }
    return result


def parse_scanner_xml(xml_text: str) -> dict[str, Any]:
    """Extract API/UI filter metadata and US Stocks compatibility from XML."""
    root = ET.fromstring(xml_text)
    instrument_list = root.find(".//InstrumentList[@varName='instrumentList']")
    if instrument_list is None:
        instrument_list = root.find(".//InstrumentList")

    us_stock_instrument: ET.Element | None = None
    if instrument_list is not None:
        for instrument in instrument_list.findall("Instrument"):
            if (instrument.findtext("name") or "").strip() == "US Stocks":
                us_stock_instrument = instrument
                break

    us_stock_filter_ids = set()
    if us_stock_instrument is not None:
        us_stock_filter_ids = set((us_stock_instrument.findtext("filters") or "").split(","))
        us_stock_filter_ids.discard("")

    api_filter_list = root.find(".//FilterList[@varName='filterList']")
    ui_filter_list = root.find(".//FilterList[@varName='uiFilters']")
    api_map = xml_filter_map(api_filter_list)
    ui_map = xml_filter_map(ui_filter_list)

    scan_codes: set[str] = set()
    scan_type_list = root.find(".//ScanTypeList")
    if scan_type_list is not None:
        for scan_type in scan_type_list.findall("ScanType"):
            code = scan_type.findtext("scanCode")
            if code:
                scan_codes.add(code)

    return {
        "us_stocks_instrument_found": us_stock_instrument is not None,
        "us_stocks_filter_ids_count": len(us_stock_filter_ids),
        "us_stocks_filter_ids": sorted(us_stock_filter_ids),
        "api_filter_codes_count": len(api_map),
        "ui_filter_codes_count": len(ui_map),
        "scan_code_found": SCAN_CODE in scan_codes,
        "scan_codes_count": len(scan_codes),
        "api_filter_map": api_map,
        "ui_filter_map": ui_map,
        "scan_codes": sorted(scan_codes),
    }


@dataclass
class ScanResult:
    test_name: str
    group: str
    tag_values: list[dict[str, str]]
    status: str
    scanner_data_end_received: bool
    result_count: int
    symbols: list[str]
    contracts: list[dict[str, Any]]
    errors: list[dict[str, Any]]
    warnings: list[dict[str, Any]]
    baseline_comparison: dict[str, Any]
    interpretation: str
    elapsed_seconds: float


class IBKRFilterTestApp(EWrapper, EClient):
    def __init__(self) -> None:
        EClient.__init__(self, self)
        self.handshake_event = threading.Event()
        self.parameters_event = threading.Event()
        self._lock = threading.Lock()
        self._active_req_id: int | None = None
        self._scan_done_event = threading.Event()
        self._scan_rows: list[dict[str, Any]] = []
        self._errors: list[dict[str, Any]] = []
        self._warnings: list[dict[str, Any]] = []
        self._next_req_id = 8100
        self.server_time_utc: str | None = None
        self.scanner_xml: str | None = None

    def nextValidId(self, orderId: int) -> None:  # noqa: N802
        self.handshake_event.set()

    def currentTime(self, time_: int) -> None:  # noqa: N802
        self.server_time_utc = datetime.fromtimestamp(time_, timezone.utc).isoformat()

    def scannerParameters(self, xml: str) -> None:  # noqa: N802
        self.scanner_xml = xml
        self.parameters_event.set()

    def error(self, reqId: int, errorCode: int, errorString: str,
              advancedOrderRejectJson: str = "") -> None:  # noqa: N802
        item = {
            "req_id": reqId,
            "code": errorCode,
            "message": errorString,
            "advanced_reject": advancedOrderRejectJson or None,
            "time_utc": utc_now(),
        }
        with self._lock:
            if errorCode in INFO_ERROR_CODES:
                self._warnings.append(item)
            else:
                self._errors.append(item)

    def scannerData(self, reqId: int, rank: int, contractDetails: Any,
                    distance: str, benchmark: str, projection: str,
                    legsStr: str) -> None:  # noqa: N802
        contract = getattr(contractDetails, "contract", None)
        if contract is None:
            return
        row = {
            "rank": rank,
            "symbol": getattr(contract, "symbol", ""),
            "sec_type": getattr(contract, "secType", ""),
            "con_id": getattr(contract, "conId", 0),
            "exchange": getattr(contract, "exchange", ""),
            "primary_exchange": getattr(contract, "primaryExchange", ""),
            "currency": getattr(contract, "currency", ""),
            "local_symbol": getattr(contract, "localSymbol", ""),
        }
        with self._lock:
            if reqId == self._active_req_id:
                self._scan_rows.append(row)

    def scannerDataEnd(self, reqId: int) -> None:  # noqa: N802
        with self._lock:
            if reqId == self._active_req_id:
                self._scan_done_event.set()

    def fetch_scanner_parameters(self) -> str:
        self.reqScannerParameters()
        if not self.parameters_event.wait(PARAMETERS_TIMEOUT_SECONDS):
            raise TimeoutError("Timed out waiting for scannerParameters XML.")
        if not self.scanner_xml:
            raise RuntimeError("IBKR returned an empty scannerParameters XML payload.")
        return self.scanner_xml

    def run_one_scan(self, test_name: str, group: str,
                     tag_pairs: list[tuple[str, str]],
                     baseline_symbols: set[str] | None = None) -> ScanResult:
        req_id = self._next_req_id
        self._next_req_id += 1
        started_monotonic = time.monotonic()
        started_epoch = time.time()

        with self._lock:
            self._active_req_id = req_id
            self._scan_rows = []
            self._scan_done_event.clear()
            self._errors = []
            self._warnings = []

        subscription = ScannerSubscription()
        subscription.numberOfRows = ROWS_PER_SCAN
        subscription.instrument = INSTRUMENT
        subscription.locationCode = LOCATION_CODE
        subscription.scanCode = SCAN_CODE

        filter_options = [TagValue(tag, value) for tag, value in tag_pairs]
        completed = False
        try:
            self.reqScannerSubscription(req_id, subscription, [], filter_options)
            completed = self._scan_done_event.wait(SCAN_TIMEOUT_SECONDS)
        except Exception as exc:  # preserve evidence if one request fails
            with self._lock:
                self._errors.append({
                    "req_id": req_id,
                    "code": "PYTHON_EXCEPTION",
                    "message": repr(exc),
                    "advanced_reject": None,
                    "time_utc": utc_now(),
                })
        finally:
            try:
                self.cancelScannerSubscription(req_id)
            except Exception:
                pass

        elapsed = round(time.monotonic() - started_monotonic, 2)
        with self._lock:
            rows = list(self._scan_rows)
            all_errors = list(self._errors)
            all_warnings = list(self._warnings)

        # Include request-scoped errors and connection-level errors emitted
        # during this specific request. Do not include older global errors.
        errors = [
            e for e in all_errors
            if e.get("req_id") == req_id
            or (e.get("req_id") == -1 and _is_after(e.get("time_utc", ""), started_epoch))
        ]
        warnings = [
            e for e in all_warnings
            if e.get("req_id") == req_id
            or (e.get("req_id") == -1 and _is_after(e.get("time_utc", ""), started_epoch))
        ]

        if errors:
            status = "ERROR"
            interpretation = "IBKR returned an error; inspect the exact code/message."
        elif not completed:
            status = "TIMEOUT"
            interpretation = "No scannerDataEnd received before timeout; inconclusive."
        elif not rows:
            status = "COMPLETED_EMPTY"
            interpretation = "Request completed with zero contracts; this alone does not prove filter validity."
        else:
            status = "COMPLETED_WITH_RESULTS"
            interpretation = "Response received. Compare symbols with baseline; this does not prove filter application."

        symbols = [r["symbol"] for r in rows]
        comparison: dict[str, Any] = {"available": baseline_symbols is not None}
        if baseline_symbols is not None:
            candidate_set = set(symbols)
            comparison.update({
                "baseline_count": len(baseline_symbols),
                "candidate_unique_count": len(candidate_set),
                "overlap_count": len(baseline_symbols & candidate_set),
                "baseline_only_count": len(baseline_symbols - candidate_set),
                "candidate_only_count": len(candidate_set - baseline_symbols),
                "same_symbol_set_as_baseline": candidate_set == baseline_symbols,
                "candidate_is_subset_of_baseline": candidate_set.issubset(baseline_symbols),
            })
            if status == "COMPLETED_WITH_RESULTS" and candidate_set != baseline_symbols:
                comparison["assessment"] = "OUTPUT_CHANGED_FILTER_MAY_HAVE_APPLIED"
            elif status == "COMPLETED_WITH_RESULTS":
                comparison["assessment"] = "NO_OBSERVABLE_DIFFERENCE_IN_TOP_RESULTS"
            else:
                comparison["assessment"] = "INCONCLUSIVE"

        return ScanResult(
            test_name=test_name,
            group=group,
            tag_values=[{"tag": key, "value": value} for key, value in tag_pairs],
            status=status,
            scanner_data_end_received=completed,
            result_count=len(rows),
            symbols=symbols,
            contracts=rows,
            errors=errors,
            warnings=warnings,
            baseline_comparison=comparison,
            interpretation=interpretation,
            elapsed_seconds=elapsed,
        )


def _is_after(iso_time: str, epoch: float) -> bool:
    try:
        parsed = datetime.fromisoformat(iso_time)
        return parsed.timestamp() >= epoch
    except (TypeError, ValueError):
        return False


def _candidate_metadata(parsed_xml: dict[str, Any]) -> dict[str, Any]:
    api_map = parsed_xml["api_filter_map"]
    ui_map = parsed_xml["ui_filter_map"]
    stock_ids = set(parsed_xml["us_stocks_filter_ids"])

    core_tags = sorted({tag for _, pairs in CORE_FILTER_TESTS for tag, _ in pairs})
    ui_tags = sorted({tag for _, pairs in UI_RESTRICTED_FINANCIAL_PROBES for tag, _ in pairs})

    core_metadata = {}
    for tag in core_tags:
        info = api_map.get(tag)
        if info:
            core_metadata[tag] = {
                **info,
                "listed_for_us_stocks": info["filter_id"] in stock_ids,
                "classification": "API_FILTER_LIST_ENTRY",
            }
        else:
            core_metadata[tag] = {
                "classification": "NOT_FOUND_IN_API_FILTER_LIST",
                "listed_for_us_stocks": False,
            }

    ui_metadata = {}
    for tag in ui_tags:
        info = ui_map.get(tag)
        if info:
            ui_metadata[tag] = {
                **info,
                "listed_for_us_stocks": info["filter_id"] in stock_ids,
                "classification": "UI_FILTER_EXPERIMENTAL",
            }
        else:
            ui_metadata[tag] = {
                "classification": "NOT_FOUND_IN_UI_FILTER_LIST",
                "listed_for_us_stocks": False,
            }

    lipper_metadata = []
    for test_name, tag, filter_id in LIPPER_NOT_FOR_US_STOCKS:
        info = api_map.get(tag)
        lipper_metadata.append({
            "test_name": test_name,
            "tag": tag,
            "filter_id": filter_id,
            "api_filter_list_entry": info is not None,
            "access": info.get("access") if info else None,
            "listed_for_us_stocks": filter_id in stock_ids,
            "decision": "SKIP_FOR_STK_US_UNLESS_RUNTIME_TEST_PROVES_OTHERWISE",
        })

    return {
        "core_api_filters": core_metadata,
        "restricted_ui_financial_probes": ui_metadata,
        "lipper_filter_compatibility": lipper_metadata,
    }


def main() -> int:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)-8s | %(message)s",
        datefmt="%H:%M:%S",
    )
    run_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_dir = OUTPUT_ROOT / f"generic_filter_test_{run_id}"
    out_dir.mkdir(parents=True, exist_ok=True)
    started_utc = utc_now()

    print("=" * 78)
    print("IBKR GENERIC SCANNER FILTER TEST — READ ONLY")
    print("No orders, positions, or account values will be requested.")
    print(f"Connection: {HOST}:{PORT} | Client ID: {CLIENT_ID}")
    print(f"Scanner: {INSTRUMENT} | {LOCATION_CODE} | {SCAN_CODE} | rows={ROWS_PER_SCAN}")
    print("=" * 78)

    app = IBKRFilterTestApp()
    try:
        logging.info("Connecting to TWS...")
        app.connect(HOST, PORT, clientId=CLIENT_ID)
        api_thread = threading.Thread(target=app.run, daemon=True, name="IBKR-API-Thread")
        api_thread.start()

        if not app.handshake_event.wait(HANDSHAKE_TIMEOUT_SECONDS):
            raise TimeoutError("No nextValidId handshake. Check TWS login, API settings, and socket port.")
        logging.info("Connected. Requesting scanner parameters XML...")

        try:
            app.reqCurrentTime()
        except Exception:
            pass
        time.sleep(0.5)

        scanner_xml = app.fetch_scanner_parameters()
        (out_dir / "scanner_parameters.xml").write_text(scanner_xml, encoding="utf-8")
        parsed_xml = parse_scanner_xml(scanner_xml)
        candidate_meta = _candidate_metadata(parsed_xml)
        (out_dir / "filter_metadata.json").write_text(
            json.dumps(candidate_meta, indent=2, ensure_ascii=False), encoding="utf-8"
        )

        if not parsed_xml["us_stocks_instrument_found"]:
            raise RuntimeError("US Stocks instrument was not found in the live scannerParameters XML.")
        if not parsed_xml["scan_code_found"]:
            raise RuntimeError(
                f"Scan code {SCAN_CODE!r} was not found in the live scannerParameters XML. "
                "Set IBKR_SCAN_CODE to a scanCode returned by your TWS session."
            )

        logging.info(
            "XML loaded: %d US Stock filter IDs; %d API filter tags; %d UI filter tags.",
            parsed_xml["us_stocks_filter_ids_count"],
            parsed_xml["api_filter_codes_count"],
            parsed_xml["ui_filter_codes_count"],
        )

        tests: list[tuple[str, str, list[tuple[str, str]]]] = []
        tests.extend((name, "CORE_API", pairs) for name, pairs in CORE_FILTER_TESTS)
        tests.extend((name, "UI_RESTRICTED_EXPERIMENTAL", pairs)
                     for name, pairs in UI_RESTRICTED_FINANCIAL_PROBES)
        tests.append((
            "combined_restricted_financial_ui_probes",
            "UI_RESTRICTED_EXPERIMENTAL_COMBINED",
            [pair for _, pairs in UI_RESTRICTED_FINANCIAL_PROBES for pair in pairs],
        ))

        results: list[ScanResult] = []
        baseline_symbols: set[str] | None = None
        baseline_before_result: ScanResult | None = None
        for index, (name, group, pairs) in enumerate(tests, start=1):
            logging.info("[%d/%d] %s | %s", index, len(tests), name, pairs)
            result = app.run_one_scan(
                name,
                group,
                pairs,
                baseline_symbols=baseline_symbols if name != "baseline_no_filters" else None,
            )
            results.append(result)
            if name == "baseline_no_filters":
                baseline_symbols = set(result.symbols)
                baseline_before_result = result
            logging.info("%s => %s | %d contracts", name, result.status, result.result_count)
            for error in result.errors:
                logging.warning("IBKR error on %s: %s %s", name, error.get("code"), error.get("message"))
            if index < len(tests):
                time.sleep(PAUSE_BETWEEN_SCANS_SECONDS)

        # Repeat baseline at the end to estimate natural scanner-result drift.
        time.sleep(PAUSE_BETWEEN_SCANS_SECONDS)
        baseline_after = app.run_one_scan(
            "baseline_repeat_end", "CONTROL", [], baseline_symbols=baseline_symbols
        )

        baseline_stability = {
            "before_count": len(baseline_symbols or set()),
            "after_count": baseline_after.result_count,
            "same_symbol_set": set(baseline_after.symbols) == (baseline_symbols or set()),
            "overlap_count": len(set(baseline_after.symbols) & (baseline_symbols or set())),
            "note": "If baseline changes between repeats, result-set differences in other tests are less conclusive.",
        }

        summary = {
            "audit_type": "IBKR TWS API Generic Scanner Filter Test",
            "started_utc": started_utc,
            "connection": {"host": HOST, "port": PORT, "client_id": CLIENT_ID},
            "environment": {
                "python": os.sys.version,
                "ibapi_version": _ibapi_version(),
            },
            "scanner": {
                "instrument": INSTRUMENT,
                "location_code": LOCATION_CODE,
                "scan_code": SCAN_CODE,
                "rows_requested": ROWS_PER_SCAN,
                "max_results_per_scan": 50,
            },
            "server_time_utc": app.server_time_utc,
            "xml_summary": {
                "us_stocks_instrument_found": parsed_xml["us_stocks_instrument_found"],
                "us_stocks_filter_ids_count": parsed_xml["us_stocks_filter_ids_count"],
                "api_filter_codes_count": parsed_xml["api_filter_codes_count"],
                "ui_filter_codes_count": parsed_xml["ui_filter_codes_count"],
                "scan_code_found": parsed_xml["scan_code_found"],
            },
            "filter_metadata": candidate_meta,
            "baseline_stability": baseline_stability,
            "core_api_filter_tests": [asdict(r) for r in results if r.group == "CORE_API"],
            "restricted_ui_financial_probes": [asdict(r) for r in results if r.group == "UI_RESTRICTED_EXPERIMENTAL"],
            "baseline_repeat_end": asdict(baseline_after),
            "global_warnings": app._warnings,
            "interpretation_rules": [
                "An XML API FilterList entry is not sufficient by itself: its filter ID must also be listed for the US Stocks instrument.",
                "A UI-only filter with REUTFUND entitlement metadata is experimental when sent through the API.",
                "Lipper filters not listed for the US Stocks instrument are excluded from stock tests.",
                "A successful scan does not prove a TagValue was applied; compare symbols with baseline and reproduce in TWS.",
                "A completed empty scan is inconclusive; inspect errors and confirm thresholds/entitlements.",
                "Scanner results contain contracts only, not financial ratio values.",
                "No orders, positions, or account values were requested.",
            ],
            "finished_utc": utc_now(),
        }
        (out_dir / "generic_filter_test.json").write_text(
            json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8"
        )

        with (out_dir / "generic_filter_test.csv").open("w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=[
                "test_name", "group", "status", "result_count", "rank", "symbol",
                "con_id", "exchange", "primary_exchange", "currency", "tag_values",
                "baseline_assessment", "errors",
            ])
            writer.writeheader()
            all_results = results + [baseline_after]
            for result in all_results:
                if result.contracts:
                    for row in result.contracts:
                        writer.writerow({
                            "test_name": result.test_name,
                            "group": result.group,
                            "status": result.status,
                            "result_count": result.result_count,
                            **{key: row.get(key) for key in [
                                "rank", "symbol", "con_id", "exchange", "primary_exchange", "currency"
                            ]},
                            "tag_values": json.dumps(result.tag_values),
                            "baseline_assessment": result.baseline_comparison.get("assessment", ""),
                            "errors": json.dumps(result.errors, ensure_ascii=False),
                        })
                else:
                    writer.writerow({
                        "test_name": result.test_name,
                        "group": result.group,
                        "status": result.status,
                        "result_count": 0,
                        "tag_values": json.dumps(result.tag_values),
                        "baseline_assessment": result.baseline_comparison.get("assessment", ""),
                        "errors": json.dumps(result.errors, ensure_ascii=False),
                    })

        print("\n" + "=" * 78)
        print("RESULTS")
        for result in results + [baseline_after]:
            print(f"{result.test_name:42s} {result.status:24s} rows={result.result_count:2d}")
            for error in result.errors:
                print(f"  ERROR {error.get('code')}: {error.get('message')}")
        print(f"Baseline stable: {baseline_stability['same_symbol_set']}")
        print(f"\nSaved: {out_dir.resolve()}")
        return 0

    except Exception as exc:
        logging.exception("Generic filter test failed: %s", exc)
        (out_dir / "fatal_error.txt").write_text(repr(exc), encoding="utf-8")
        return 1
    finally:
        try:
            if app.isConnected():
                app.disconnect()
        except Exception:
            pass


def _ibapi_version() -> str | None:
    try:
        from importlib.metadata import version
        return version("ibapi")
    except Exception:
        return None


if __name__ == "__main__":
    raise SystemExit(main())
