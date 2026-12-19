import pytest

from ibkr_value.config import ConfigError, Settings, load_settings


def test_defaults_are_paper():
    s = load_settings(env={})
    assert (s.host, s.port, s.environment) == ("127.0.0.1", 7497, "PAPER")
    assert s.client_id == 31


def test_environment_variables_are_read():
    s = load_settings(env={"IBKR_PORT": "7498", "IBKR_CLIENT_ID": "40", "IBKR_ENVIRONMENT": "paper"})
    assert (s.port, s.client_id, s.environment) == (7498, 40, "PAPER")


def test_overrides_beat_environment():
    s = load_settings(env={"IBKR_CLIENT_ID": "40"}, client_id=41)
    assert s.client_id == 41


def test_account_prefixes_parsed():
    s = load_settings(env={"IBKR_ACCOUNT_PREFIXES": "du, df"})
    assert s.allowed_account_prefixes == ("DU", "DF")


@pytest.mark.parametrize("env", [{"IBKR_PORT": "abc"}, {"IBKR_PORT": "70000"}, {"IBKR_PORT": "0"},
                                 {"IBKR_CLIENT_ID": "0"}, {"IBKR_CLIENT_ID": "x"}, {"IBKR_CONNECT_TIMEOUT": "-1"}])
def test_invalid_values_raise(env):
    with pytest.raises(ConfigError):
        load_settings(env=env)


def test_empty_prefix_list_rejected():
    with pytest.raises(ConfigError):
        load_settings(env={}, allowed_account_prefixes=())


def test_settings_are_frozen():
    with pytest.raises(Exception):
        Settings().port = 1
