#!/usr/bin/env python3
"""IBKR TWS API capability audit (read-only; no order placement).

Tests, against the user's own TWS session:
  1. Socket connection and server time
  2. Scanner parameter XML and one small market-scanner request
  3. Contract details for one test symbol (default: NVDA)
  4. Delayed market-data request
  5. One year of daily historical bars

Fundamental company financial statements are deliberately NOT requested:
IBKR's current official FAQ says fundamental data is not available via the API.
The report records this limitation explicitly.

This script contains no placeOrder call and does not submit trading orders.
"""

from __future__ import annotations

import argparse
import csv
import json
import logging
import platform
import sys
import threading
import time
import traceback
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Any

try:
    from ibapi.client import EClient
    from ibapi.contract import Contract
    from ibapi.scanner import ScannerSubscription
    from ibapi.wrapper import EWrapper
except ImportError as exc:  # Friendly setup error for Windows users.
    raise SystemExit(
        "Could not import IBKR's official ibapi package.\n"
        "Install the official TWS API Python package, then try again.\n"
        "See README.md in this folder for the supported installation steps.\n"
        f"Original error: {exc}"
    )


LOG = logging.getLogger("ibkr_capability_audit")


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def json_safe(value: Any) -> Any:
    """Convert values into JSON-compatible representations."""
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, dict):
        return {str(k): json_safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [json_safe(v) for v in value]
    return str(value)


def save_json(path: Path, payload: Any) -> None:
    path.write_text(
        json.dumps(json_safe(payload), indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


def get_ibapi_version() -> str:
    try:
        return version("ibapi")
    except PackageNotFoundError:
        return "unknown (package metadata not found)"


def build_stock_contract(symbol: str) -> Contract:
    contract = Contract()
    contract.symbol = symbol.upper().strip()
    contract.secType = "STK"
    contract.exchange = "SMART"
    contract.currency = "USD"
    return contract


class AuditApp(EWrapper, EClient):
    """Small EWrapper/EClient app that stores callback results for the audit."""

    def __init__(self) -> None:
        EClient.__init__(self, self)

        self.connected_event = threading.Event()
        self.current_time_event = threading.Event()
        self.scanner_parameters_event = threading.Event()
        self.scanner_done_events: dict[int, threading.Event] = {}
        self.contract_events: dict[int, threading.Event] = {}
        self.market_snapshot_events: dict[int, threading.Event] = {}
        self.historical_events: dict[int, threading.Event] = {}

        self.next_order_id: int | None = None
        self.server_time: int | None = None
        self.managed_accounts: list[str] = []
        self.scanner_xml: str | None = None

        self.scanner_results: dict[int, list[dict[str, Any]]] = {}
        self.contract_details: dict[int, list[dict[str, Any]]] = {}
        self.market_data: dict[int, dict[str, Any]] = {}
        self.historical_bars: dict[int, list[dict[str, Any]]] = {}
        self.errors: list[dict[str, Any]] = []
        self._lock = threading.Lock()

    # ---------- Connection and common callbacks ----------
    def nextValidId(self, orderId: int) -> None:  # noqa: N802 (IBKR callback name)
        self.next_order_id = orderId
        self.connected_event.set()
        LOG.info("Connected to TWS. API nextValidId received.")

    def managedAccounts(self, accountsList: str) -> None:  # noqa: N802
        self.managed_accounts = [x.strip() for x in accountsList.split(",") if x.strip()]

    def currentTime(self, time_: int) -> None:  # noqa: N802
        self.server_time = time_
        self.current_time_event.set()

    def connectionClosed(self) -> None:  # noqa: N802
        LOG.warning("TWS API connection closed.")

    def error(self, reqId: int, *args: Any) -> None:  # noqa: N802
        """Handle both older and newer ibapi error callback signatures."""
        error_time = None
        error_code: int | None = None
        error_message = "Unknown IBKR API error"
        advanced_reject = None

        try:
            if len(args) >= 3 and isinstance(args[1], int):
                # Newer signature: reqId, errorTime, errorCode, errorString, ...
                error_time = args[0]
                error_code = args[1]
                error_message = str(args[2])
                if len(args) >= 4:
                    advanced_reject = args[3]
            elif len(args) >= 2:
                # Older signature: reqId, errorCode, errorString, ...
                error_code = int(args[0])
                error_message = str(args[1])
                if len(args) >= 3:
                    advanced_reject = args[2]
            elif len(args) == 1:
                error_message = str(args[0])
        except (TypeError, ValueError):
            error_message = " | ".join(str(x) for x in args)

        item = {
            "timestamp_utc": utc_now(),
            "req_id": reqId,
            "error_time": error_time,
            "error_code": error_code,
            "message": error_message,
            "advanced_reject": advanced_reject,
        }
        with self._lock:
            self.errors.append(item)

        # IBKR connectivity/status messages are commonly informational.
        informational = {2104, 2106, 2107, 2108, 2158, 2119, 2152}
        if error_code in informational:
            LOG.info("IBKR status %s (reqId=%s): %s", error_code, reqId, error_message)
        else:
            LOG.warning("IBKR message %s (reqId=%s): %s", error_code, reqId, error_message)

    # ---------- Scanner callbacks ----------
    def scannerParameters(self, xml: str) -> None:  # noqa: N802
        self.scanner_xml = xml
        self.scanner_parameters_event.set()

    def scannerData(
        self,
        reqId: int,
        rank: int,
        contractDetails: Any,
        distance: str,
        benchmark: str,
        projection: str,
        legsStr: str,
    ) -> None:  # noqa: N802
        contract = getattr(contractDetails, "contract", None)
        row = {
            "rank": rank,
            "symbol": getattr(contract, "symbol", None),
            "local_symbol": getattr(contract, "localSymbol", None),
            "con_id": getattr(contract, "conId", None),
            "sec_type": getattr(contract, "secType", None),
            "exchange": getattr(contract, "exchange", None),
            "primary_exchange": getattr(contract, "primaryExchange", None),
            "currency": getattr(contract, "currency", None),
            "distance": distance,
            "benchmark": benchmark,
            "projection": projection,
        }
        self.scanner_results.setdefault(reqId, []).append(row)

    def scannerDataEnd(self, reqId: int) -> None:  # noqa: N802
        event = self.scanner_done_events.get(reqId)
        if event:
            event.set()

    # ---------- Contract details callbacks ----------
    def contractDetails(self, reqId: int, contractDetails: Any) -> None:  # noqa: N802
        contract = getattr(contractDetails, "contract", None)
        row = {
            "symbol": getattr(contract, "symbol", None),
            "local_symbol": getattr(contract, "localSymbol", None),
            "con_id": getattr(contract, "conId", None),
            "sec_type": getattr(contract, "secType", None),
            "exchange": getattr(contract, "exchange", None),
            "primary_exchange": getattr(contract, "primaryExchange", None),
            "currency": getattr(contract, "currency", None),
            "long_name": getattr(contractDetails, "longName", None),
            "market_name": getattr(contractDetails, "marketName", None),
            "industry": getattr(contractDetails, "industry", None),
            "category": getattr(contractDetails, "category", None),
            "subcategory": getattr(contractDetails, "subcategory", None),
            "time_zone_id": getattr(contractDetails, "timeZoneId", None),
            "valid_exchanges": getattr(contractDetails, "validExchanges", None),
            "min_tick": getattr(contractDetails, "minTick", None),
        }
        self.contract_details.setdefault(reqId, []).append(row)

    def contractDetailsEnd(self, reqId: int) -> None:  # noqa: N802
        event = self.contract_events.get(reqId)
        if event:
            event.set()

    # ---------- Market data callbacks ----------
    def marketDataType(self, reqId: int, marketDataType: int) -> None:  # noqa: N802
        self.market_data.setdefault(reqId, {})["market_data_type"] = marketDataType

    def tickPrice(self, reqId: int, tickType: int, price: float, attrib: Any) -> None:  # noqa: N802
        if price is None or price < 0:
            return
        names = {1: "bid", 2: "ask", 4: "last", 6: "high", 7: "low", 9: "close", 14: "open"}
        key = names.get(tickType, f"tick_price_{tickType}")
        self.market_data.setdefault(reqId, {})[key] = price

    def tickSize(self, reqId: int, tickType: int, size: Any) -> None:  # noqa: N802
        names = {0: "bid_size", 3: "ask_size", 5: "last_size", 8: "volume"}
        key = names.get(tickType, f"tick_size_{tickType}")
        self.market_data.setdefault(reqId, {})[key] = size

    def tickString(self, reqId: int, tickType: int, value: str) -> None:  # noqa: N802
        # Tick type 45 is commonly LAST_TIMESTAMP; retain any returned string.
        self.market_data.setdefault(reqId, {}).setdefault("string_ticks", {})[str(tickType)] = value

    def tickSnapshotEnd(self, reqId: int) -> None:  # noqa: N802
        event = self.market_snapshot_events.get(reqId)
        if event:
            event.set()

    # ---------- Historical data callbacks ----------
    def historicalData(self, reqId: int, bar: Any) -> None:  # noqa: N802
        row = {
            "date": getattr(bar, "date", None),
            "open": getattr(bar, "open", None),
            "high": getattr(bar, "high", None),
            "low": getattr(bar, "low", None),
            "close": getattr(bar, "close", None),
            "volume": getattr(bar, "volume", None),
            "average": getattr(bar, "average", None),
            "bar_count": getattr(bar, "barCount", None),
        }
        self.historical_bars.setdefault(reqId, []).append(row)

    def historicalDataEnd(self, reqId: int, start: str, end: str) -> None:  # noqa: N802
        event = self.historical_events.get(reqId)
        if event:
            event.set()


class CapabilityAudit:
    def __init__(self, args: argparse.Namespace) -> None:
        self.args = args
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.output_dir = Path(args.output_dir).resolve() / f"ibkr_audit_{stamp}"
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.app = AuditApp()
        self.reader_thread: threading.Thread | None = None
        self.summary: dict[str, Any] = {
            "audit_started_utc": utc_now(),
            "symbol_tested": args.symbol.upper(),
            "connection": {"host": args.host, "port": args.port, "client_id": args.client_id},
            "environment": {
                "python": sys.version,
                "platform": platform.platform(),
                "ibapi_version": get_ibapi_version(),
            },
            "tests": {},
            "limitations": {
                "fundamental_company_data": {
                    "status": "NOT_AVAILABLE_VIA_TWS_API",
                    "details": "IBKR's current official FAQ states that fundamental data is not available via the API. No fundamental-data request was sent.",
                }
            },
        }

    def wait(self, event: threading.Event, seconds: float, label: str) -> bool:
        ok = event.wait(seconds)
        if not ok:
            LOG.warning("Timed out waiting for %s after %.1f seconds.", label, seconds)
        return ok

    def connect(self) -> bool:
        LOG.info("Connecting to TWS at %s:%s (clientId=%s)...", self.args.host, self.args.port, self.args.client_id)
        try:
            self.app.connect(self.args.host, self.args.port, self.args.client_id)
        except Exception as exc:
            self.summary["tests"]["connection"] = {"status": "FAILED", "reason": str(exc)}
            LOG.exception("Socket connection failed.")
            return False

        self.reader_thread = threading.Thread(target=self.app.run, name="IBKR-API-Reader", daemon=True)
        self.reader_thread.start()
        ok = self.wait(self.app.connected_event, self.args.connect_timeout, "nextValidId / API handshake")
        self.summary["tests"]["connection"] = {
            "status": "PASSED" if ok else "FAILED",
            "next_valid_id_received": self.app.next_order_id is not None,
        }
        return ok

    def test_server_time(self) -> None:
        try:
            self.app.current_time_event.clear()
            self.app.reqCurrentTime()
            ok = self.wait(self.app.current_time_event, 8, "server time")
            value = self.app.server_time
            if value:
                from datetime import datetime as dt
                server_time = dt.fromtimestamp(value, tz=timezone.utc).isoformat()
            else:
                server_time = None
            self.summary["tests"]["server_time"] = {
                "status": "PASSED" if ok else "NO_RESPONSE",
                "unix_time": value,
                "utc": server_time,
            }
        except Exception as exc:
            self.summary["tests"]["server_time"] = {"status": "FAILED", "reason": str(exc)}

    def test_scanner_parameters(self) -> tuple[list[str], list[str]]:
        LOG.info("Requesting scanner parameter XML...")
        self.app.scanner_parameters_event.clear()
        try:
            self.app.reqScannerParameters()
            ok = self.wait(self.app.scanner_parameters_event, self.args.scanner_timeout, "scanner parameters")
        except Exception as exc:
            self.summary["tests"]["scanner_parameters"] = {"status": "FAILED", "reason": str(exc)}
            return [], []

        xml = self.app.scanner_xml
        if not ok or not xml:
            self.summary["tests"]["scanner_parameters"] = {"status": "NO_RESPONSE"}
            return [], []

        xml_path = self.output_dir / "scanner_parameters.xml"
        xml_path.write_text(xml, encoding="utf-8")

        scan_codes: list[str] = []
        location_codes: list[str] = []
        filter_codes: list[str] = []
        instrument_types: list[str] = []
        try:
            root = ET.fromstring(xml)
            for node in root.findall(".//ScanType/scanCode"):
                if node.text and node.text.strip():
                    scan_codes.append(node.text.strip())
            for node in root.findall(".//Location/locationCode"):
                if node.text and node.text.strip():
                    location_codes.append(node.text.strip())
            for node in root.findall(".//RangeFilter/AbstractField/code"):
                if node.text and node.text.strip():
                    filter_codes.append(node.text.strip())
            for node in root.findall(".//Instrument/type"):
                if node.text and node.text.strip():
                    instrument_types.append(node.text.strip())
        except ET.ParseError as exc:
            LOG.warning("Could not parse scanner XML: %s", exc)

        # Save a compact inventory so the next development step uses observed values.
        inventory = {
            "scan_codes_count": len(scan_codes),
            "scan_codes_sample": scan_codes[:150],
            "location_codes_count": len(location_codes),
            "location_codes_sample": location_codes[:150],
            "instrument_types": instrument_types,
            "filter_codes_count": len(filter_codes),
            "filter_codes": filter_codes,
            "note": "TWS may return parameters that are not all available to API scanners. Validate each selected field by an actual request.",
        }
        save_json(self.output_dir / "scanner_parameters_summary.json", inventory)
        self.summary["tests"]["scanner_parameters"] = {
            "status": "PASSED",
            "xml_file": str(xml_path),
            "scan_codes_count": len(scan_codes),
            "location_codes_count": len(location_codes),
            "instrument_types": instrument_types,
            "filter_codes_count": len(filter_codes),
            "filter_codes": filter_codes,
        }
        return scan_codes, location_codes

    def test_scanner(self, scan_codes: list[str], location_codes: list[str]) -> None:
        if self.args.no_scanner:
            self.summary["tests"]["market_scanner"] = {"status": "SKIPPED_BY_USER"}
            return

        # Prefer the known US hot-by-volume scan, but only if returned by this TWS session.
        scan_code = self.args.scan_code
        if scan_code not in scan_codes:
            scan_code = scan_codes[0] if scan_codes else ""
        location_code = self.args.location_code
        if location_code not in location_codes:
            us_locations = [x for x in location_codes if x.startswith("STK.US.")]
            location_code = us_locations[0] if us_locations else (location_codes[0] if location_codes else "")

        if not scan_code or not location_code:
            self.summary["tests"]["market_scanner"] = {
                "status": "SKIPPED_NO_COMPATIBLE_PARAMETERS",
                "requested_scan_code": self.args.scan_code,
                "requested_location_code": self.args.location_code,
            }
            return

        req_id = 5001
        self.app.scanner_done_events[req_id] = threading.Event()
        self.app.scanner_results[req_id] = []

        sub = ScannerSubscription()
        sub.instrument = "STK"
        sub.locationCode = location_code
        sub.scanCode = scan_code
        sub.numberOfRows = min(max(self.args.scanner_rows, 1), 50)

        LOG.info("Running small scanner test: instrument=STK location=%s scan=%s rows=%s", location_code, scan_code, sub.numberOfRows)
        try:
            self.app.reqScannerSubscription(req_id, sub, [], [])
            ok = self.wait(self.app.scanner_done_events[req_id], self.args.scanner_timeout, "scanner results")
        except Exception as exc:
            self.summary["tests"]["market_scanner"] = {"status": "FAILED", "reason": str(exc)}
            return
        finally:
            try:
                self.app.cancelScannerSubscription(req_id)
            except Exception:
                pass

        rows = self.app.scanner_results.get(req_id, [])
        save_json(self.output_dir / "scanner_results.json", rows)
        self.summary["tests"]["market_scanner"] = {
            "status": "PASSED" if ok and rows else ("NO_RESULTS" if ok else "TIMEOUT_OR_ERROR"),
            "scan_code": scan_code,
            "location_code": location_code,
            "requested_rows": sub.numberOfRows,
            "returned_rows": len(rows),
            "results_file": str(self.output_dir / "scanner_results.json"),
            "important_limit": "IBKR documents a maximum of 50 results per scan code; scanner results contain contracts, not quote fields.",
        }

    def test_contract_details(self) -> Any | None:
        symbol = self.args.symbol.upper()
        req_id = 5002
        self.app.contract_events[req_id] = threading.Event()
        self.app.contract_details[req_id] = []
        LOG.info("Requesting contract details for %s...", symbol)
        try:
            self.app.reqContractDetails(req_id, build_stock_contract(symbol))
            ok = self.wait(self.app.contract_events[req_id], self.args.contract_timeout, "contract details")
        except Exception as exc:
            self.summary["tests"]["contract_details"] = {"status": "FAILED", "reason": str(exc)}
            return None

        rows = self.app.contract_details.get(req_id, [])
        save_json(self.output_dir / f"contract_details_{symbol}.json", rows)
        self.summary["tests"]["contract_details"] = {
            "status": "PASSED" if ok and rows else ("NO_MATCH" if ok else "TIMEOUT_OR_ERROR"),
            "symbol": symbol,
            "matching_contracts": len(rows),
            "details_file": str(self.output_dir / f"contract_details_{symbol}.json"),
        }
        if not rows:
            return None

        # Use the SMART contract returned by IBKR for subsequent tests.
        from ibapi.contract import Contract
        contract = Contract()
        first = rows[0]
        contract.symbol = symbol
        contract.secType = first.get("sec_type") or "STK"
        contract.exchange = "SMART"
        contract.currency = first.get("currency") or "USD"
        if first.get("primary_exchange"):
            contract.primaryExchange = first["primary_exchange"]
        if first.get("con_id"):
            contract.conId = int(first["con_id"])
        return contract

    def test_market_data(self, contract: Any) -> None:
        req_id = 5003
        self.app.market_snapshot_events[req_id] = threading.Event()
        self.app.market_data[req_id] = {}
        LOG.info("Requesting delayed market data type=%s for %s...", self.args.market_data_type, self.args.symbol.upper())
        try:
            self.app.reqMarketDataType(self.args.market_data_type)
            # Snapshot mode is a single request and avoids leaving a streaming line open.
            self.app.reqMktData(req_id, contract, "", True, False, [])
            got_end = self.wait(self.app.market_snapshot_events[req_id], self.args.market_timeout, "market-data snapshot end")
        except Exception as exc:
            self.summary["tests"]["market_data"] = {"status": "FAILED", "reason": str(exc)}
            return

        data = self.app.market_data.get(req_id, {})
        save_json(self.output_dir / f"market_data_{self.args.symbol.upper()}.json", data)
        has_quote = any(k in data for k in ("bid", "ask", "last", "close"))
        self.summary["tests"]["market_data"] = {
            "status": "PASSED" if has_quote else ("NO_QUOTE_FIELDS" if got_end else "TIMEOUT_OR_ERROR"),
            "requested_market_data_type": self.args.market_data_type,
            "actual_market_data_type": data.get("market_data_type"),
            "returned_fields": sorted(data.keys()),
            "data_file": str(self.output_dir / f"market_data_{self.args.symbol.upper()}.json"),
            "note": "A missing quote may indicate permissions, market hours, delayed-data availability, or snapshot coverage; inspect errors.json before drawing a conclusion.",
        }

    def test_historical_data(self, contract: Any) -> None:
        req_id = 5004
        self.app.historical_events[req_id] = threading.Event()
        self.app.historical_bars[req_id] = []
        LOG.info("Requesting %s of daily TRADES bars for %s...", self.args.historical_duration, self.args.symbol.upper())
        try:
            self.app.reqHistoricalData(
                req_id,
                contract,
                "",
                self.args.historical_duration,
                "1 day",
                "TRADES",
                1,  # Regular Trading Hours only
                1,  # yyyyMMdd date format for daily bars
                False,
                [],
            )
            ok = self.wait(self.app.historical_events[req_id], self.args.historical_timeout, "historical data")
        except Exception as exc:
            self.summary["tests"]["historical_data"] = {"status": "FAILED", "reason": str(exc)}
            return
        finally:
            try:
                self.app.cancelHistoricalData(req_id)
            except Exception:
                pass

        bars = self.app.historical_bars.get(req_id, [])
        csv_path = self.output_dir / f"historical_{self.args.symbol.upper()}_daily.csv"
        fieldnames = ["date", "open", "high", "low", "close", "volume", "average", "bar_count"]
        with csv_path.open("w", newline="", encoding="utf-8-sig") as handle:
            writer = csv.DictWriter(handle, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(bars)

        self.summary["tests"]["historical_data"] = {
            "status": "PASSED" if ok and bars else ("NO_BARS" if ok else "TIMEOUT_OR_ERROR"),
            "duration": self.args.historical_duration,
            "bar_size": "1 day",
            "what_to_show": "TRADES",
            "regular_trading_hours_only": True,
            "returned_bars": len(bars),
            "first_bar_date": bars[0]["date"] if bars else None,
            "last_bar_date": bars[-1]["date"] if bars else None,
            "csv_file": str(csv_path),
        }

    def run(self) -> int:
        LOG.info("Output folder: %s", self.output_dir)
        if not self.connect():
            self.finish()
            return 2

        try:
            self.test_server_time()
            scan_codes, location_codes = self.test_scanner_parameters()
            self.test_scanner(scan_codes, location_codes)
            contract = self.test_contract_details()
            if contract is not None:
                self.test_market_data(contract)
                self.test_historical_data(contract)
            else:
                self.summary["tests"]["market_data"] = {"status": "SKIPPED_NO_CONTRACT"}
                self.summary["tests"]["historical_data"] = {"status": "SKIPPED_NO_CONTRACT"}
        except KeyboardInterrupt:
            LOG.warning("Audit interrupted by user.")
            self.summary["audit_status"] = "INTERRUPTED"
        except Exception as exc:
            LOG.exception("Unexpected audit failure.")
            self.summary["audit_status"] = "FAILED_WITH_EXCEPTION"
            self.summary["exception"] = str(exc)
            self.summary["traceback"] = traceback.format_exc()
        finally:
            self.finish()

        statuses = [v.get("status", "UNKNOWN") for v in self.summary.get("tests", {}).values()]
        failures = sum(1 for x in statuses if x in {"FAILED", "TIMEOUT_OR_ERROR"})
        self.summary["audit_status"] = self.summary.get("audit_status", "COMPLETED_WITH_WARNINGS" if failures else "COMPLETED")
        return 1 if failures else 0

    def finish(self) -> None:
        self.summary["audit_finished_utc"] = utc_now()
        # Mask account identifiers: retain only account count and paper/live prefix hints.
        account_prefixes = [a[:2] for a in self.app.managed_accounts]
        self.summary["account_context"] = {
            "accounts_reported": len(self.app.managed_accounts),
            "account_prefixes_only": account_prefixes,
            "note": "Full account identifiers are intentionally not written to the report. Confirm Paper Trading in the TWS login/session itself.",
        }
        self.summary["errors_file"] = str(self.output_dir / "errors.json")
        save_json(self.output_dir / "errors.json", self.app.errors)
        save_json(self.output_dir / "audit_summary.json", self.summary)
        try:
            if self.app.isConnected():
                self.app.disconnect()
        except Exception:
            pass
        LOG.info("Audit finished. Summary: %s", self.output_dir / "audit_summary.json")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Read-only IBKR TWS API capability audit. No orders are placed."
    )
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=7497, help="TWS Paper default used in this setup")
    parser.add_argument("--client-id", type=int, default=21)
    parser.add_argument("--symbol", default="NVDA")
    parser.add_argument("--scan-code", default="HOT_BY_VOLUME")
    parser.add_argument("--location-code", default="STK.US.MAJOR")
    parser.add_argument("--scanner-rows", type=int, default=10)
    parser.add_argument("--no-scanner", action="store_true", help="Only inspect scanner parameters; do not run a market scan")
    parser.add_argument("--market-data-type", type=int, choices=(1, 2, 3, 4), default=3,
                        help="1=Live, 2=Frozen, 3=Delayed, 4=Delayed Frozen; default 3")
    parser.add_argument("--historical-duration", default="1 Y")
    parser.add_argument("--output-dir", default="output")
    parser.add_argument("--connect-timeout", type=float, default=15)
    parser.add_argument("--scanner-timeout", type=float, default=15)
    parser.add_argument("--contract-timeout", type=float, default=15)
    parser.add_argument("--market-timeout", type=float, default=12)
    parser.add_argument("--historical-timeout", type=float, default=35)
    return parser.parse_args()


def main() -> int:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)-8s | %(message)s",
        datefmt="%H:%M:%S",
    )
    args = parse_args()
    print("=" * 72)
    print("IBKR TWS API CAPABILITY AUDIT — READ ONLY")
    print("No orders will be submitted.")
    print(f"Target: {args.host}:{args.port} | Client ID: {args.client_id} | Symbol: {args.symbol.upper()}")
    print(f"ibapi version: {get_ibapi_version()}")
    print("=" * 72)
    audit = CapabilityAudit(args)
    return audit.run()


if __name__ == "__main__":
    raise SystemExit(main())
