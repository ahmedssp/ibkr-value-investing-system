"""Shared Paper-only connection (Phase 1 steps 2-4).

Order of operations in ``connect()``:
  1. Paper-only guard (before any network activity)
  2. client-ID validation and lease
  3. socket connect and handshake (``nextValidId``)
  4. account-type guard from managedAccounts prefixes (disconnects if not Paper)
The ibapi app blocks every order-related method. ibapi is imported lazily so tests run without TWS.
"""
from __future__ import annotations

import logging
import threading
from datetime import datetime, timezone
from typing import Any, Callable, List, Optional

from .client_registry import ClientIdLease, ClientIdRegistry, validate_client_id
from .config import Settings
from .diagnostics import account_summary, build_report
from .errors import ClassifiedError, classify_callback, is_fatal_before_handshake
from .guards import BLOCKED_ORDER_METHODS, GuardError, assert_paper_account, assert_paper_only, order_blocker
from .rate_limiter import RateLimiter
from .request_ids import RequestIdManager

LOG = logging.getLogger("ibkr_value.connection")


class IBKRConnectionError(RuntimeError):
    pass


class Callbacks:
    """Thread-safe sink for ibapi callbacks. Stores only masked account information."""

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.handshake = threading.Event()
        self.accounts_event = threading.Event()
        self.time_event = threading.Event()
        self.failed = threading.Event()
        self.next_valid_id: Optional[int] = None
        self.account_prefixes: List[str] = []
        self.account_count = 0
        self.server_time: Optional[int] = None
        self.errors: List[ClassifiedError] = []

    def on_next_valid_id(self, order_id: int) -> None:
        self.next_valid_id = order_id
        self.handshake.set()

    def on_managed_accounts(self, accounts_list: str) -> None:
        items = [a.strip() for a in (accounts_list or "").split(",") if a.strip()]
        with self.lock:
            self.account_count = len(items)
            self.account_prefixes = [a[:2].upper() for a in items]  # prefix only; numbers are dropped here
        self.accounts_event.set()

    def on_current_time(self, t: int) -> None:
        self.server_time = t
        self.time_event.set()

    def on_error(self, req_id: int, *args: Any) -> None:
        err = classify_callback(req_id, *args)
        with self.lock:
            self.errors.append(err)
        level = {"info": logging.INFO, "warning": logging.WARNING, "error": logging.ERROR}[err.severity]
        LOG.log(level, "IBKR %s %s (reqId=%s): %s", err.code, err.category, err.req_id, err.message)
        if is_fatal_before_handshake(err) and not self.handshake.is_set():
            self.failed.set()

    def on_connection_closed(self) -> None:
        LOG.warning("TWS API connection closed.")


def build_default_app(callbacks: Callbacks):
    """Build the real ibapi app. Order methods are overridden to refuse."""
    from ibapi.client import EClient
    from ibapi.wrapper import EWrapper

    class _App(EWrapper, EClient):
        def __init__(self) -> None:
            EWrapper.__init__(self)
            EClient.__init__(self, self)

        def nextValidId(self, orderId):  # noqa: N802
            callbacks.on_next_valid_id(orderId)

        def managedAccounts(self, accountsList):  # noqa: N802
            callbacks.on_managed_accounts(accountsList)

        def currentTime(self, time):  # noqa: N802
            callbacks.on_current_time(time)

        def connectionClosed(self):  # noqa: N802
            callbacks.on_connection_closed()

        def error(self, reqId, *args):  # noqa: N802
            callbacks.on_error(reqId, *args)

    for name in BLOCKED_ORDER_METHODS:
        setattr(_App, name, order_blocker(name))
    return _App()


class IBKRConnection:
    def __init__(self, settings: Settings, *, app_factory: Optional[Callable[[Callbacks], Any]] = None,
                 registry: Optional[ClientIdRegistry] = None,
                 rate_limiter: Optional[RateLimiter] = None,
                 request_ids: Optional[RequestIdManager] = None) -> None:
        self.settings = settings
        self.callbacks = Callbacks()
        self._app_factory = app_factory or build_default_app
        self.registry = registry or ClientIdRegistry(settings.lock_dir)
        self.limiter = rate_limiter or RateLimiter(settings.messages_per_second, 1.0)
        self.request_ids = request_ids or RequestIdManager()
        self.app: Any = None
        self._thread: Optional[threading.Thread] = None
        self._lease: Optional[ClientIdLease] = None

    # ---- lifecycle -------------------------------------------------
    def connect(self) -> None:
        assert_paper_only(self.settings)          # 1. before any network activity
        validate_client_id(self.settings)         # 2a. reserved IDs
        self._lease = self.registry.acquire(self.settings.client_id)  # 2b. no shared client ID
        try:
            self.app = self._app_factory(self.callbacks)
            self.app.connect(self.settings.host, self.settings.port, self.settings.client_id)
            self._thread = threading.Thread(target=self.app.run, name="IBKR-API-Reader", daemon=True)
            self._thread.start()
            self._wait_handshake()
            self._check_account_type()
        except Exception:
            self.disconnect()
            raise

    def _wait_handshake(self) -> None:
        deadline = self.settings.connect_timeout
        step = 0.05
        waited = 0.0
        while waited < deadline:
            if self.callbacks.failed.is_set():
                raise IBKRConnectionError("TWS refused or could not complete the connection (see classified errors).")
            if self.callbacks.handshake.wait(step):
                return
            waited += step
        raise IBKRConnectionError(
            f"No nextValidId within {deadline}s. Check that TWS Paper is logged in and the API socket is enabled."
        )

    def _check_account_type(self) -> None:
        if not self.callbacks.accounts_event.wait(self.settings.account_wait_timeout):
            raise GuardError("No managedAccounts message arrived, so Paper status cannot be confirmed; disconnecting.")
        assert_paper_account(self.callbacks.account_prefixes, self.settings)

    def disconnect(self) -> None:
        try:
            if self.app is not None:
                self.app.disconnect()
        except Exception:
            LOG.exception("Error while disconnecting")
        finally:
            if self._lease is not None:
                self._lease.release()
                self._lease = None
            self.app = None

    def __enter__(self):
        self.connect()
        return self

    def __exit__(self, *exc):
        self.disconnect()

    # ---- requests --------------------------------------------------
    def request_server_time(self) -> Optional[str]:
        self.callbacks.time_event.clear()
        self.limiter.acquire()
        self.app.reqCurrentTime()
        if not self.callbacks.time_event.wait(self.settings.request_timeout):
            return None
        return datetime.fromtimestamp(self.callbacks.server_time, timezone.utc).isoformat(timespec="seconds")

    def diagnostics(self, server_time_utc: Optional[str]) -> dict:
        cb = self.callbacks
        return build_report(
            self.settings,
            server_version=self.app.serverVersion() if self.app else None,
            tws_connection_time=self.app.twsConnectionTime() if self.app else None,
            server_time_utc=server_time_utc,
            next_valid_id_received=cb.next_valid_id is not None,
            accounts=account_summary(cb.account_prefixes, cb.account_count),
            errors=[e.__dict__ for e in cb.errors],
        )
