import pytest

from ibkr_value.client_registry import ClientIdError, ClientIdInUseError, ClientIdRegistry, validate_client_id
from ibkr_value.config import Settings


def test_second_lease_for_same_id_is_refused(tmp_path):
    reg = ClientIdRegistry(str(tmp_path))
    lease = reg.acquire(31)
    with pytest.raises(ClientIdInUseError):
        reg.acquire(31)
    assert reg.describe(31)["role"] == "application"
    lease.release()
    reg.acquire(31).release()


def test_different_ids_coexist_and_release_removes_lock(tmp_path):
    reg = ClientIdRegistry(str(tmp_path))
    a, b = reg.acquire(31), reg.acquire(32)
    a.release()
    assert reg.describe(31) is None and reg.describe(32) is not None
    b.release()


def test_context_manager_releases(tmp_path):
    reg = ClientIdRegistry(str(tmp_path))
    with reg.acquire(40):
        assert reg.describe(40)
    assert reg.describe(40) is None


def test_force_release_clears_stale_lock(tmp_path):
    reg = ClientIdRegistry(str(tmp_path))
    reg.acquire(31)
    assert reg.force_release(31) is True
    assert reg.force_release(31) is False


@pytest.mark.parametrize("cid", [12, 13, 21, 23])
def test_reserved_ids_refused_unless_allowed(cid):
    with pytest.raises(ClientIdError):
        validate_client_id(Settings(client_id=cid))
    validate_client_id(Settings(client_id=cid, allow_reserved_client_ids=True))
