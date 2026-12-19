"""Real ibapi client against an offline fake TWS: proves the handshake, threading,
account guard, server-time request, and clean disconnect work without a live TWS."""
import json

import pytest

pytest.importorskip("ibapi")

from fake_tws import FakeTWS  # noqa: E402

from ibkr_value.config import Settings  # noqa: E402
from ibkr_value.connection import IBKRConnection  # noqa: E402
from ibkr_value.guards import GuardError  # noqa: E402


def settings_for(server, tmp_path, **kw):
    # The fake listens on an ephemeral port; the Paper-port guard is bypassed ONLY in this test
    # by subclassing, so production settings can never be affected.
    return Settings(port=server.port, lock_dir=str(tmp_path / "locks"), connect_timeout=5,
                    account_wait_timeout=3, request_timeout=3, **kw)


class _TestConnection(IBKRConnection):
    def connect(self):
        import ibkr_value.connection as c
        original = c.assert_paper_only
        c.assert_paper_only = lambda s: None
        try:
            super().connect()
        finally:
            c.assert_paper_only = original


def test_full_flow_with_real_ibapi_client(tmp_path):
    server = FakeTWS().start()
    try:
        with _TestConnection(settings_for(server, tmp_path)) as conn:
            t = conn.request_server_time()
            report = conn.diagnostics(t)
        assert t == "2026-12-19T10:00:00+00:00"
        assert report["connection"]["server_version"] == 176
        assert report["connection"]["next_valid_id_received"] is True
        assert report["accounts"] == {"accounts_reported": 1, "account_prefixes_only": ["DU"]}
        assert "1234567" not in json.dumps(report)
        assert "71" in server.received_msg_ids
    finally:
        server.close()


def test_live_looking_account_is_refused_with_real_client(tmp_path):
    server = FakeTWS(accounts="U7654321").start()
    try:
        with pytest.raises(GuardError, match="not Paper"):
            _TestConnection(settings_for(server, tmp_path)).connect()
    finally:
        server.close()
