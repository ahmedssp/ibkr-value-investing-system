import pytest

from ibkr_value.config import Settings
from ibkr_value.guards import (GuardError, OrderBlockedError, assert_paper_account, assert_paper_only,
                               check_paper_only, order_blocker)


def test_default_settings_pass():
    assert check_paper_only(Settings()) == []
    assert_paper_only(Settings())


@pytest.mark.parametrize("port", [7496, 4001, 4002, 7498, 1])  # safety-scan: allow
def test_non_paper_ports_are_refused(port):
    with pytest.raises(GuardError):
        assert_paper_only(Settings(port=port))


def test_live_port_message_names_the_problem():
    with pytest.raises(GuardError, match="Live-trading port"):
        assert_paper_only(Settings(port=7496))  # safety-scan: allow


@pytest.mark.parametrize("env", ["LIVE", "paper", "", "PAPER ", "DEMO"])
def test_environment_must_be_exactly_paper(env):
    with pytest.raises(GuardError):
        assert_paper_only(Settings(environment=env))


def test_remote_host_refused_and_localhost_accepted():
    with pytest.raises(GuardError):
        assert_paper_only(Settings(host="192.168.1.20"))
    assert_paper_only(Settings(host="localhost"))


def test_paper_account_prefix_accepted():
    assert_paper_account(["DU"], Settings())


@pytest.mark.parametrize("prefixes", [[], ["U1"], ["DU", "U1"], ["F2"]])
def test_non_paper_or_missing_accounts_refused(prefixes):
    with pytest.raises(GuardError):
        assert_paper_account(prefixes, Settings())


def test_order_blocker_raises():
    class Dummy:
        placeOrder = order_blocker("placeOrder")  # safety-scan: allow

    with pytest.raises(OrderBlockedError, match="never places"):
        Dummy().placeOrder(1, None, None)  # safety-scan: allow
