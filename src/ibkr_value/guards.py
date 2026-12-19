"""Paper-only and no-order safety guards (Master Plan rules 3 and 4).

Guards run BEFORE any network activity. They refuse rather than warn.
"""
from __future__ import annotations

from typing import Sequence

from .config import LIVE_PORTS, LOCAL_HOSTS, PAPER_PORT, Settings


class GuardError(RuntimeError):
    """A safety guard refused the requested operation."""


class OrderBlockedError(GuardError):
    """An order-related API method was called. Order functionality does not exist in this project."""


BLOCKED_ORDER_METHODS = ("placeOrder", "cancelOrder", "reqGlobalCancel", "exerciseOptions")  # safety-scan: allow


def check_paper_only(settings: Settings) -> list:
    """Return a list of violations (empty when the configuration is Paper-only)."""
    problems = []
    if settings.environment != "PAPER":
        problems.append(f"environment must be exactly 'PAPER', got {settings.environment!r}")
    if settings.port in LIVE_PORTS:
        problems.append(f"port {settings.port} is a Live-trading port and is refused")
    if settings.port != PAPER_PORT:
        problems.append(f"port must be {PAPER_PORT} (TWS Paper), got {settings.port}")
    if settings.host not in LOCAL_HOSTS:
        problems.append(f"host must be local ({', '.join(sorted(LOCAL_HOSTS))}), got {settings.host!r}")
    return problems


def assert_paper_only(settings: Settings) -> None:
    problems = check_paper_only(settings)
    if problems:
        raise GuardError("Paper-only guard refused the configuration: " + "; ".join(problems))


def assert_paper_account(account_prefixes: Sequence[str], settings: Settings) -> None:
    """Second guard, after the handshake: the reported account type must look like Paper.

    Only two-character prefixes are passed in; account numbers are never handled here.
    """
    if not account_prefixes:
        raise GuardError("No account was reported, so Paper status cannot be confirmed; disconnecting.")
    allowed = tuple(p.upper() for p in settings.allowed_account_prefixes)
    bad = [p for p in account_prefixes if p.upper() not in allowed]
    if bad:
        raise GuardError(
            "Reported account type is not Paper (prefix not in allowed list "
            f"{list(allowed)}); disconnecting. Offending prefixes: {sorted(set(bad))}"
        )


def order_blocker(method_name: str):
    """Return a replacement for an order-related API method that always refuses."""

    def _blocked(self, *args, **kwargs):
        raise OrderBlockedError(
            f"{method_name} is blocked: this project never places, modifies, or cancels orders."
        )

    _blocked.__name__ = method_name
    return _blocked
