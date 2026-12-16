from unittest.mock import patch

import pytest

from tools.computer_use import cua_backend

pytestmark = pytest.mark.platforms("linux")

_VAR = "CUA_DRIVER_RS_ENABLE_WAYLAND"


def _child_env(base_env, native_wayland):
    config = {"computer_use": {"native_wayland": native_wayland}}
    with patch("hermes_cli.config.load_config", return_value=config):
        return cua_backend.cua_driver_child_env(base_env)


def test_configured_native_wayland_reaches_linux_wayland_child():
    assert _child_env({"WAYLAND_DISPLAY": "wayland-1"}, True)[_VAR] == "1"


def test_native_wayland_not_injected_without_wayland_display_or_opt_in():
    assert _VAR not in _child_env({"DISPLAY": ":0"}, True)
    assert _VAR not in _child_env({"WAYLAND_DISPLAY": "wayland-1"}, False)


_A11Y_VAR = "CUA_DRIVER_RS_A11Y_ADVERTISE_MODE"


def test_unknown_desktop_never_claims_screen_reader():
    # #169728: no XDG_CURRENT_DESKTOP (gateway service predates the graphical
    # session) made cua-driver claim ScreenReaderEnabled and start Orca.
    assert _child_env({"DISPLAY": ":0"}, False)[_A11Y_VAR] == "is_enabled_only"


def test_known_desktop_keeps_driver_a11y_defaults():
    env = _child_env({"XDG_CURRENT_DESKTOP": "COSMIC"}, False)
    assert _A11Y_VAR not in env


def test_explicit_a11y_advertise_mode_wins():
    env = _child_env({_A11Y_VAR: "all"}, False)
    assert env[_A11Y_VAR] == "all"


def test_desktop_identity_recovered_from_systemd_user_env(monkeypatch):
    for key in ("XDG_CURRENT_DESKTOP", "XDG_SESSION_DESKTOP", "DESKTOP_SESSION", _A11Y_VAR):
        monkeypatch.delenv(key, raising=False)
    identity = {"XDG_CURRENT_DESKTOP": "COSMIC", "XDG_SESSION_DESKTOP": "cosmic"}
    with patch.object(cua_backend, "_systemd_user_desktop_identity", return_value=identity), \
            patch("hermes_cli.config.load_config", return_value={"computer_use": {}}):
        env = cua_backend.cua_driver_child_env()
    assert env["XDG_CURRENT_DESKTOP"] == "COSMIC"
    assert env["XDG_SESSION_DESKTOP"] == "cosmic"
    # Identity recovered, so the driver's own COSMIC a11y default applies.
    assert _A11Y_VAR not in env
