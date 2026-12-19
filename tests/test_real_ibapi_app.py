import pytest

pytest.importorskip("ibapi")

from ibkr_value.connection import Callbacks, build_default_app
from ibkr_value.guards import OrderBlockedError


@pytest.mark.parametrize("name,args", [
    ("placeOrder", (1, None, None)),  # safety-scan: allow
    ("cancelOrder", (1,)),  # safety-scan: allow
    ("reqGlobalCancel", ()),  # safety-scan: allow
    ("exerciseOptions", (1, None, 1, 1, "", 1)),  # safety-scan: allow
])
def test_real_app_blocks_every_order_method(name, args):
    app = build_default_app(Callbacks())
    with pytest.raises(OrderBlockedError):
        getattr(app, name)(*args)


def test_real_app_routes_both_error_signatures():
    cb = Callbacks()
    app = build_default_app(cb)
    app.error(-1, 2104, "Market data farm connection is OK:usfarm")
    app.error(-1, 1766138400000, 2106, "HMDS data farm connection is OK:ushmds")
    assert [e.code for e in cb.errors] == [2104, 2106]


def test_real_app_keeps_only_account_prefixes():
    cb = Callbacks()
    app = build_default_app(cb)
    app.managedAccounts("DU1234567,DU7654321")
    assert cb.account_prefixes == ["DU", "DU"] and cb.account_count == 2
    assert "1234567" not in repr(vars(cb))
