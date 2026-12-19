"""Environment attestation records (addendum sections 2, 3, 5.1).

Settings the API cannot report are recorded as MANUAL_ATTESTATION by the user.
Values the API returns are recorded as API_RETURNED. Account numbers and names are refused.
"""
from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import List, Optional

EVIDENCE_TYPES = ("MANUAL_ATTESTATION", "API_RETURNED")
_ACCOUNT_LIKE = re.compile(r"\b(?:DU|DF|DI|U|F|I)[A-Z]?\d{5,}\b")


class AttestationError(ValueError):
    pass


def contains_account_identifier(text: str) -> bool:
    return bool(_ACCOUNT_LIKE.search(text or ""))


@dataclass
class Attestation:
    setting: str
    value: str
    source: str
    evidence_type: str = "MANUAL_ATTESTATION"
    attested_by: str = "user"
    detectable_by_api: bool = False
    applies_to_tests: List[str] = field(default_factory=list)
    recorded_at_utc: str = ""
    note: Optional[str] = None

    def __post_init__(self) -> None:
        if self.evidence_type not in EVIDENCE_TYPES:
            raise AttestationError(f"evidence_type must be one of {EVIDENCE_TYPES}")
        if self.evidence_type == "API_RETURNED" and self.attested_by == "user":
            self.attested_by = "api"
        for text in (self.setting, self.value, self.source, self.note or ""):
            if contains_account_identifier(text):
                raise AttestationError("attestation text looks like it contains an account identifier")


def save_attestations(path: Path, records: List[Attestation]) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"schema_version": 1, "records": [asdict(r) for r in records]}
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def load_attestations(path: Path) -> List[Attestation]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return [Attestation(**r) for r in data["records"]]


def seed_records() -> List[Attestation]:
    """Settings the owner attested from screenshots on 2026-12-17 (addendum sections 3.1 and 3.2)."""
    ts = "2026-12-17T00:00:00Z"
    tws = "TWS Configuration > API > Settings (user screenshot)"
    acct = "IBKR Account Management (user screenshot; screenshot truncated at the bottom)"

    def rec(setting, value, source, tests, note=None):
        return Attestation(setting=setting, value=value, source=source, applies_to_tests=tests,
                           recorded_at_utc=ts, note=note)

    return [
        rec("Read-Only API", "enabled", tws, ["order_safety"]),
        rec("Socket port", "7497", tws, ["paper_guard"]),
        rec("Enable ActiveX and Socket Clients", "enabled", tws, ["connection"]),
        rec("Auto-fallback to delayed market data when real-time is unavailable", "enabled", tws,
            ["market_data"], "Explains market_data_type 3 seen in the 2026-12-16 audit"),
        rec("Send market data in lots for US stocks for dual-mode API clients", "disabled", tws, ["volume_unit"]),
        rec("Send volumes in lots from all market data sources for US stocks", "disabled", tws, ["volume_unit"]),
        rec("Master API client ID", "blank", tws, ["connection"]),
        rec("Timeout to send bulk data to API", "30", tws, ["connection"]),
        rec("Reject messages above maximum allowed message rate", "disabled", tws, ["pacing"],
            "TWS does not enforce pacing here; the program's own rate limiter must"),
        rec("Historical data range reported to the API", "Requested Window", tws, ["historical_data"]),
        rec("Logging level", "Error", tws, ["diagnostics"]),
        rec("Create API message log file", "enabled", tws, ["diagnostics"], "Logs may contain account identifiers; never commit them"),
        rec("Include market data in API log file", "enabled", tws, ["diagnostics"]),
        rec("API Precautions: all eight Bypass options", "all unchecked",
            "TWS Configuration > API > Precautions (user screenshot)", ["order_safety"]),
        rec("Market Data API Acknowledgement", "enabled; form signed 2026-11-27", acct, ["market_data"]),
        rec("Market data subscriber status", "Non-Professional", acct, ["market_data"]),
        rec("Reuters Fundamentals subscription", "not found by the user", acct, ["fundamentals"],
            "UNVERIFIED: the screenshot was truncated; entitlement_status stays UNVERIFIED"),
    ]
