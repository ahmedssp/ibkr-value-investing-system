import json

import pytest

from ibkr_value.client_registry import ClientIdInUseError, ClientIdRegistry
from ibkr_value.config import Settings
from ibkr_value.connection import IBKRConnection, IBKRConnectionError
from ibkr_value.guards import GuardError


class FakeApp:
    def __init__(self, cb, accounts="DU1234567", handshake=True, fatal=False):
        self.cb, self.accounts, self.handshake, self.fatal = cb, accounts, handshake, fatal
        self.disconnected = False
        self.connect_args = None

    def connect(self, host, port, client_id):
        self.connect_args = (host, port, client_id)

    def run(self):
        if self.fatal:
            self.cb.on_error(-1, 502, "Couldn't connect to TWS.")
            return
        if self.handshake:
            self.cb.on_next_valid_id(1)
        if self.accounts is not None:
            self.cb.on_managed_accounts(self.accounts)

    def disconnect(self):
        self.disconnected = True

    def serverVersion(self):
        return 176

    def twsConnectionTime(self):
        return b"20261219 10:00:00"

    def reqCurrentTime(self):
        self.cb.on_current_time(1766138400)


def make(tmp_path, **kw):
    box = {}

    def factory(cb):
        box["app"] = FakeApp(cb, **kw)
        return box["app"]

    s = Settings(lock_dir=str(tmp_path / "locks"), connect_timeout=0.5, account_wait_timeout=0.5)
    return IBKRConnection(s, app_factory=factory), box


def test_live_port_refused_before_any_network_or_lock(tmp_path):
    called = []
    s = Settings(port=7496, lock_dir=str(tmp_path / "locks"))  # safety-scan: allow
    conn = IBKRConnection(s, app_factory=lambda cb: called.append(1))
    with pytest.raises(GuardError):
        conn.connect()
    assert called == [] and not (tmp_path / "locks").exists()


def test_happy_path_masks_accounts_and_releases_lock(tmp_path):
    conn, box = make(tmp_path)
    with conn:
        assert box["app"].connect_args == ("127.0.0.1", 7497, 31)
        t = conn.request_server_time()
        report = conn.diagnostics(t)
    assert t.endswith("+00:00")
    assert report["accounts"] == {"accounts_reported": 1, "account_prefixes_only": ["DU"]}
    assert "1234567" not in json.dumps(report)
    assert box["app"].disconnected
    assert ClientIdRegistry(str(tmp_path / "locks")).describe(31) is None


def test_non_paper_account_disconnects_and_releases(tmp_path):
    conn, box = make(tmp_path, accounts="U7654321")
    with pytest.raises(GuardError, match="not Paper"):
        conn.connect()
    assert box["app"].disconnected
    assert ClientIdRegistry(str(tmp_path / "locks")).describe(31) is None


def test_missing_accounts_message_refused(tmp_path):
    conn, box = make(tmp_path, accounts=None)
    with pytest.raises(GuardError):
        conn.connect()
    assert box["app"].disconnected


def test_handshake_timeout(tmp_path):
    conn, box = make(tmp_path, handshake=False, accounts=None)
    with pytest.raises(IBKRConnectionError, match="nextValidId"):
        conn.connect()
    assert box["app"].disconnected


def test_fatal_connectivity_error_fails_fast(tmp_path):
    conn, box = make(tmp_path, fatal=True)
    with pytest.raises(IBKRConnectionError):
        conn.connect()
    assert conn.callbacks.errors[0].category == "CONNECTIVITY"


def test_client_id_collision_detected_before_factory(tmp_path):
    called = []
    s = Settings(lock_dir=str(tmp_path / "locks"))
    ClientIdRegistry(s.lock_dir).acquire(31)
    conn = IBKRConnection(s, app_factory=lambda cb: called.append(1))
    with pytest.raises(ClientIdInUseError):
        conn.connect()
    assert called == []


def test_rate_limiter_is_used_for_requests(tmp_path):
    calls = []

    class Spy:
        def acquire(self):
            calls.append(1)

    box = {}
    s = Settings(lock_dir=str(tmp_path / "locks"), connect_timeout=0.5, account_wait_timeout=0.5)
    conn = IBKRConnection(s, app_factory=lambda cb: box.setdefault("a", FakeApp(cb)), rate_limiter=Spy())
    with conn:
        conn.request_server_time()
    assert calls == [1]
