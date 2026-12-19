import json
from pathlib import Path

import pytest

from ibkr_value.errors import classify, classify_callback, is_fatal_before_handshake, parse_error_callback

ROOT = Path(__file__).resolve().parents[1]
AUDIT_ERRORS = ROOT / "evidence/2026-12-16_capability_audit/errors.json"
FILTER_JSON = ROOT / "evidence/2026-12-16_generic_filter_test/generic_filter_test.json"


def test_scanner_cancelled_is_informational():
    e = classify(5001, 162, "Historical Market Data Service error message:API scanner subscription cancelled: 5001")
    assert (e.category, e.severity, e.evidence) == ("SCANNER_CANCELLED", "info", "observed")


def test_disabled_filter_is_a_real_restriction():
    e = classify(8101, 162, "Historical Market Data Service error message:Scanner filter maxPeRatio is disabled.")
    assert (e.category, e.severity, e.capability_hint) == ("FILTER_DISABLED", "error", "DISABLED_BY_IBKR")


def test_same_code_162_two_meanings_differ():
    a = classify(1, 162, "API scanner subscription cancelled")
    b = classify(1, 162, "Scanner filter priceAbove is disabled.")
    assert a.category != b.category


def test_162_other_variants():
    assert classify(1, 162, "Historical data request pacing violation").category == "PACING_VIOLATION"
    assert classify(1, 162, "HMDS query returned no data: NVDA@SMART Trades").category == "NO_HISTORICAL_DATA"
    assert classify(1, 162, "something else entirely").category == "HMDS_OR_SCANNER_OTHER"


def test_366_after_cancel_is_noise():
    e = classify(5004, 366, "No historical data query found for ticker id:5004")
    assert (e.category, e.severity) == ("HISTORICAL_CANCEL_NOISE", "info")


@pytest.mark.parametrize("code", [2104, 2106, 2158])
def test_data_farm_status_codes(code):
    assert classify(-1, code, "Market data farm connection is OK").severity == "info"


def test_connectivity_and_entitlement():
    assert is_fatal_before_handshake(classify(-1, 502, "Couldn't connect to TWS."))
    assert not is_fatal_before_handshake(classify(-1, 1102, "Connectivity restored"))
    assert classify(7, 10089, "Requested market data requires additional subscription").category == "MARKET_DATA_ENTITLEMENT"
    assert classify(7, 321, "Error validating request: Snapshot market data subscription is not applicable to generic ticks").category == "SNAPSHOT_WITH_GENERIC_TICKS"


def test_unknown_error_is_never_ignored():
    e = classify(3, 99999, "novel failure")
    assert (e.category, e.severity) == ("UNCLASSIFIED", "warning")


def test_both_callback_signatures_parse():
    old = parse_error_callback(5, 2104, "farm ok")
    new = parse_error_callback(5, 1766138400000, 2104, "farm ok", "")
    assert (old["code"], old["message"]) == (2104, "farm ok")
    assert (new["code"], new["message"], new["error_time"]) == (2104, "farm ok", 1766138400000)
    assert classify_callback(5, 2104, "farm ok").category == classify_callback(5, 1, 2104, "farm ok").category
    assert parse_error_callback(5, "just text")["code"] is None


@pytest.mark.skipif(not AUDIT_ERRORS.exists(), reason="evidence not present")
def test_every_error_in_the_audit_evidence_is_classified():
    for item in json.loads(AUDIT_ERRORS.read_text(encoding="utf-8")):
        e = classify(item["req_id"], item["error_code"], item["message"])
        assert e.category != "UNCLASSIFIED", item


@pytest.mark.skipif(not FILTER_JSON.exists(), reason="evidence not present")
def test_filter_test_evidence_disabled_filters_classified():
    data = json.loads(FILTER_JSON.read_text(encoding="utf-8"))
    found = 0
    for test in data["restricted_ui_financial_probes"]:
        for err in test.get("errors", []):
            if err["code"] == 162:
                assert classify(err["req_id"], 162, err["message"]).category == "FILTER_DISABLED"
                found += 1
    assert found >= 5
