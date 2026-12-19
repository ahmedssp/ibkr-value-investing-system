import json
from pathlib import Path

import pytest

from ibkr_value.attestation import (Attestation, AttestationError, contains_account_identifier,
                                    load_attestations, save_attestations, seed_records)

ROOT = Path(__file__).resolve().parents[1]


def test_seed_records_are_manual_and_dated():
    recs = seed_records()
    assert len(recs) == 17
    assert all(r.evidence_type == "MANUAL_ATTESTATION" and r.recorded_at_utc for r in recs)
    assert next(r for r in recs if r.setting == "Read-Only API").value == "enabled"


def test_round_trip(tmp_path):
    p = tmp_path / "a.json"
    save_attestations(p, seed_records())
    assert [r.setting for r in load_attestations(p)] == [r.setting for r in seed_records()]


def test_account_identifiers_are_refused():
    assert contains_account_identifier("account DU1234567")
    with pytest.raises(AttestationError):
        Attestation(setting="x", value="DU1234567", source="s")


def test_invalid_evidence_type_rejected():
    with pytest.raises(AttestationError):
        Attestation(setting="x", value="y", source="s", evidence_type="GUESS")


def test_api_returned_defaults_attested_by_api():
    assert Attestation(setting="x", value="y", source="s", evidence_type="API_RETURNED").attested_by == "api"


def test_tracked_config_matches_seed_and_has_no_accounts():
    path = ROOT / "config" / "environment_attestation.json"
    text = path.read_text(encoding="utf-8")
    assert not contains_account_identifier(text)
    assert len(json.loads(text)["records"]) == len(seed_records())
