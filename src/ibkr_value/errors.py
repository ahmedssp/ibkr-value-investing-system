"""Error classification by code AND message text (Master Plan 5.4-1, Phase 1 step 3).

Evidence labels:
  observed             seen in the 2026-12-16 evidence files
  documented_unverified  from general IBKR API knowledge; verify when first seen in a real run
Unknown errors are never ignored: they are reported as UNCLASSIFIED warnings.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Optional

INFO, WARNING, ERROR = "info", "warning", "error"


@dataclass(frozen=True)
class ClassifiedError:
    req_id: int
    code: Optional[int]
    message: str
    category: str
    severity: str
    capability_hint: Optional[str] = None  # e.g. DISABLED_BY_IBKR
    evidence: str = "documented_unverified"
    error_time: Optional[int] = None
    advanced_reject: Optional[str] = None


def parse_error_callback(req_id: int, *args: Any) -> dict:
    """Accept both ibapi ``error`` signatures.

    Older: (errorCode, errorString[, advancedOrderRejectJson])
    Newer: (errorTime, errorCode, errorString[, advancedOrderRejectJson])
    """
    error_time = None
    advanced = None
    code: Optional[int] = None
    message = "Unknown IBKR API error"
    try:
        if len(args) >= 3 and isinstance(args[1], int):
            error_time, code, message = args[0], args[1], str(args[2])
            advanced = args[3] if len(args) >= 4 else None
        elif len(args) >= 2:
            code, message = int(args[0]), str(args[1])
            advanced = args[2] if len(args) >= 3 else None
        elif len(args) == 1:
            message = str(args[0])
    except (TypeError, ValueError):
        message = " | ".join(str(a) for a in args)
        code = None
    return {"req_id": req_id, "code": code, "message": message,
            "error_time": error_time, "advanced_reject": advanced or None}


_I = re.IGNORECASE
_DATA_FARM_STATUS = {2104, 2106, 2107, 2108, 2119, 2158, 2152}
_DATA_FARM_BROKEN = {2103, 2105, 2157}
_CONNECTIVITY = {1100: ERROR, 1101: WARNING, 1102: INFO, 1300: ERROR, 502: ERROR, 504: ERROR, 509: ERROR}
_ENTITLEMENT = {354, 10089, 10090, 10167, 10168, 10197}


def classify(req_id: int, code: Optional[int], message: str, **extra) -> ClassifiedError:
    msg = message or ""

    def make(category, severity, hint=None, evidence="documented_unverified"):
        return ClassifiedError(req_id, code, msg, category, severity, hint, evidence,
                               extra.get("error_time"), extra.get("advanced_reject"))

    if code == 162:
        if re.search(r"scanner subscription cancelled", msg, _I):
            return make("SCANNER_CANCELLED", INFO, evidence="observed")
        if re.search(r"scanner filter .* is disabled", msg, _I):
            return make("FILTER_DISABLED", ERROR, "DISABLED_BY_IBKR", "observed")
        if re.search(r"pacing", msg, _I):
            return make("PACING_VIOLATION", WARNING)
        if re.search(r"returned no data|no data", msg, _I):
            return make("NO_HISTORICAL_DATA", WARNING)
        return make("HMDS_OR_SCANNER_OTHER", WARNING)
    if code == 366 and re.search(r"no historical data query found", msg, _I):
        return make("HISTORICAL_CANCEL_NOISE", INFO, evidence="observed")
    if code in (2104, 2106, 2158):
        return make("DATA_FARM_STATUS", INFO, evidence="observed")
    if code in _DATA_FARM_STATUS:
        return make("DATA_FARM_STATUS", INFO)
    if code in _DATA_FARM_BROKEN:
        return make("DATA_FARM_BROKEN", WARNING)
    if code in _CONNECTIVITY:
        return make("CONNECTIVITY", _CONNECTIVITY[code])
    if code in _ENTITLEMENT:
        return make("MARKET_DATA_ENTITLEMENT", WARNING)
    if code == 200:
        return make("CONTRACT_NOT_FOUND", ERROR)
    if code == 321 and re.search(r"snapshot.*generic|generic.*snapshot", msg, _I):
        return make("SNAPSHOT_WITH_GENERIC_TICKS", ERROR)
    return make("UNCLASSIFIED", WARNING)


def classify_callback(req_id: int, *args: Any) -> ClassifiedError:
    parsed = parse_error_callback(req_id, *args)
    return classify(parsed["req_id"], parsed["code"], parsed["message"],
                    error_time=parsed["error_time"], advanced_reject=parsed["advanced_reject"])


def is_fatal_before_handshake(err: ClassifiedError) -> bool:
    """Errors that mean the connection will not come up (502 cannot connect, 504 not connected)."""
    return err.category == "CONNECTIVITY" and err.code in (502, 504)
