"""The SEC contact: from the environment first, then the macOS Keychain; never a request without one."""
import pytest

from valuescreen import sec


def test_the_environment_wins_over_the_keychain(monkeypatch):
    monkeypatch.setenv("SEC_USER_AGENT", "Env Name env@example.com")
    monkeypatch.setattr(sec, "_from_keychain", lambda: "Key Name key@example.com")
    assert sec.user_agent() == "Env Name env@example.com"


def test_the_keychain_is_used_when_the_environment_has_none(monkeypatch):
    monkeypatch.delenv("SEC_USER_AGENT", raising=False)
    monkeypatch.setattr(sec, "_from_keychain", lambda: "Key Name key@example.com")
    assert sec.user_agent() == "Key Name key@example.com"


def test_no_contact_stops_before_any_request(monkeypatch):
    monkeypatch.delenv("SEC_USER_AGENT", raising=False)
    monkeypatch.setattr(sec, "_from_keychain", lambda: "")
    with pytest.raises(sec.SecError, match="value-screener-sec-user-agent"):
        sec.user_agent()
