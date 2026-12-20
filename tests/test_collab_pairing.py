"""Tests for system-browser AnkiCollab device pairing inside AnkizinSetupWizard."""
from __future__ import annotations

import time

import requests
from aqt.qt import QScrollArea

from src.projekt_anki_notetypes.onboarding import engine, wizard as wizard_mod
from src.projekt_anki_notetypes.onboarding.wizard import AnkizinSetupWizard


def _new_user_info() -> dict:
    return {
        "scenario": "new",
        "settings": {"deck_key": "decke-schaufeln-reiche"},
        "deck_key": "decke-schaufeln-reiche",
        "collab_status": "missing",
        "collab_logged_in": False,
        "subscribed": False,
        "installed_did": 0,
        "collab_settings": {},
        "ankihub_decks": [],
        "tag_sources": {
            "has_collab": False,
            "has_ankihub": False,
            "has_legacy_apkg": False,
            "legacy_versions": [],
        },
        "has_content": False,
        "old_decks": [],
        "configured": False,
        "preset_ready": False,
        "ankiweb": False,
    }


def _pump_until(qapp, predicate, timeout_s: float = 2.0) -> None:
    deadline = time.monotonic() + timeout_s
    while not predicate():
        qapp.processEvents()
        if time.monotonic() >= deadline:
            raise AssertionError("Timed out waiting for Qt pairing worker/signal")
        time.sleep(0.01)
    qapp.processEvents()


def test_engine_pairing_http_helpers(monkeypatch):
    assert engine.collab_interpret_poll(200, {"status": "approved"}) == "approved"
    assert engine.collab_interpret_poll(200, {"status": "pending"}) == "pending"
    assert engine.collab_interpret_poll(200, {}) == "retry"
    assert engine.collab_interpret_poll(403, {}) == "rejected"
    assert engine.collab_interpret_poll(404, {}) == "expired"
    assert engine.collab_interpret_poll(410, {}) == "expired"
    assert engine.collab_interpret_poll(500, {}) == "retry"

    calls = []

    class _Resp:
        def __init__(self, status_code, data=None, json_err=False):
            self.status_code = status_code
            self._data = data
            self._json_err = json_err

        def json(self):
            if self._json_err:
                raise ValueError("bad json")
            return self._data

    def _fake_post(url, json=None, timeout=None, verify=None):
        calls.append((url, json, timeout, verify))
        if url.endswith("/pair/init"):
            return _Resp(200, {"code": "ABCD-1234", "poll_token": "tok-1", "expires_in": 180})
        return _Resp(200, {"status": "approved", "token": "jwt-ok", "refresh_token": "ref-ok"})

    monkeypatch.setattr(requests, "post", _fake_post)

    init_res = engine.collab_pair_init(device_id="dev-9")
    assert init_res == {"ok": True, "code": "ABCD-1234", "poll_token": "tok-1", "expires_in": 180}
    assert calls[0][0].endswith("/pair/init")
    assert calls[0][1] == {"device_id": "dev-9"}

    poll_res = engine.collab_pair_poll("tok-1")
    assert poll_res["outcome"] == "approved"
    assert poll_res["body"]["token"] == "jwt-ok"
    assert poll_res["token"] == "tok-1"

    monkeypatch.setattr(requests, "post", lambda *a, **kw: _Resp(502, {}))
    assert engine.collab_pair_init(device_id="dev-9")["ok"] is False
    assert engine.collab_pair_poll("tok-1")["outcome"] == "retry"

    monkeypatch.setattr(requests, "post", lambda *a, **kw: _Resp(410, json_err=True))
    assert engine.collab_pair_poll("tok-1") == {"outcome": "expired", "body": {}, "token": "tok-1"}

    def _raise_timeout(*a, **kw):
        raise requests.Timeout("timed out")

    monkeypatch.setattr(requests, "post", _raise_timeout)
    timeout_res = engine.collab_pair_init(device_id="dev-9")
    assert timeout_res["ok"] is False
    assert "rechtzeitig" in timeout_res["error"]

    def _raise_conn(*a, **kw):
        raise RuntimeError("offline")

    monkeypatch.setattr(requests, "post", _raise_conn)
    assert engine.collab_pair_poll("tok-1") == {"outcome": "retry", "body": {}, "token": "tok-1"}


def test_wizard_system_browser_signup_pairing_and_auto_advance(qapp, mock_mw, monkeypatch):
    opened_urls: list[str] = []
    stored_tokens: list[dict] = []
    poll_outcomes = iter(
        [
            {"outcome": "pending", "body": {}, "token": "pt-1"},
            {"outcome": "approved", "body": {"token": "jwt-1", "refresh_token": "ref-1"}, "token": "pt-1"},
        ]
    )

    monkeypatch.setattr(wizard_mod.webbrowser, "open", lambda u: opened_urls.append(u) or True)
    monkeypatch.setattr(engine, "collab_signup_url", lambda: "https://ankicollab.com/signup")
    monkeypatch.setattr(engine, "collab_pairing_url", lambda c: f"https://ankicollab.com/pair?code={c}")
    monkeypatch.setattr(
        engine,
        "collab_pair_init",
        lambda: {"ok": True, "code": "PASS-7788", "poll_token": "pt-1", "expires_in": 120},
    )
    monkeypatch.setattr(engine, "collab_pair_poll", lambda tok: next(poll_outcomes))
    monkeypatch.setattr(engine, "collab_store_login_result", lambda body: stored_tokens.append(body) or True)

    wiz = AnkizinSetupWizard(info_override=_new_user_info())
    wiz.show()
    wiz.go("account")
    qapp.processEvents()
    assert wiz.current == "account"

    # Account page fits cleanly without horizontal overflow
    sa = wiz.findChild(QScrollArea)
    assert sa is not None and sa.widget() is not None
    assert sa.widget().width() <= sa.viewport().width()

    # Step 1 button opens system browser on /signup (for passkey / keychain / Bitwarden support)
    wiz._sign_up()
    assert opened_urls == ["https://ankicollab.com/signup"]

    # Step 2 starts /pair/init and opens /pair?code=... in system default browser
    wiz._sign_in()
    _pump_until(qapp, lambda: len(opened_urls) == 2)
    assert opened_urls[1] == "https://ankicollab.com/pair?code=PASS-7788"
    assert "PASS-7788" in wiz._status_lbl.text()
    assert wiz._pair_poll_timer.isActive()

    # First poll: pending
    wiz._pair_poll_once()
    _pump_until(qapp, lambda: wiz._pair_outstanding == "")
    assert wiz.current == "account"

    # Second poll: approved -> saves token, stops timers, and auto-advances past account
    wiz._pair_poll_once()
    _pump_until(qapp, lambda: wiz.current != "account")
    assert stored_tokens == [{"token": "jwt-1", "refresh_token": "ref-1"}]
    assert "Bei AnkiCollab angemeldet" in wiz.summary
    assert not wiz._pair_poll_timer.isActive()
    assert not wizard_mod._ACTIVE_PAIR_WORKERS
    wiz.close()


def test_wizard_pairing_expiry_rejection_cleanup_and_classic_fallback(qapp, mock_mw, monkeypatch):
    opened_urls: list[str] = []
    monkeypatch.setattr(wizard_mod.webbrowser, "open", lambda u: opened_urls.append(u) or True)
    monkeypatch.setattr(engine, "collab_pairing_url", lambda c: f"https://ankicollab.com/pair?code={c}")
    monkeypatch.setattr(
        engine,
        "collab_pair_init",
        lambda: {"ok": True, "code": "EXP-111", "poll_token": "pt-exp", "expires_in": 60},
    )

    wiz = AnkizinSetupWizard(info_override=_new_user_info())
    wiz.show()
    wiz.go("account")

    # Simulate expiry stops poll timer & notifies user
    wiz._sign_in()
    _pump_until(qapp, lambda: wiz._pair_token == "pt-exp")
    assert wiz._pair_poll_timer.isActive()
    wiz._on_pair_poll_result({"outcome": "expired", "body": {}, "token": "pt-exp"})
    assert not wiz._pair_poll_timer.isActive()
    assert "abgelaufen" in wiz._status_lbl.text()

    # Simulate rejection stops poll timer & notifies user
    wiz._sign_in()
    _pump_until(qapp, lambda: wiz._pair_token == "pt-exp")
    wiz._on_pair_poll_result({"outcome": "rejected", "body": {}, "token": "pt-exp"})
    assert not wiz._pair_poll_timer.isActive()
    assert "abgelehnt" in wiz._status_lbl.text()

    # Navigating back stops active pairing cleanly
    wiz._sign_in()
    _pump_until(qapp, lambda: wiz._pair_token == "pt-exp")
    assert wiz._pair_poll_timer.isActive()
    wiz.go("welcome")
    assert not wiz._pair_poll_timer.isActive()
    assert wiz._pair_token == ""

    # Classic password login fallback still works cleanly
    wiz.go("account")
    classic_calls = []
    logged_state = {"ok": False}
    monkeypatch.setattr(engine, "collab_is_logged_in", lambda: logged_state["ok"])

    def _fake_classic(parent):
        classic_calls.append(parent)
        logged_state["ok"] = True

    monkeypatch.setattr(engine, "collab_open_login", _fake_classic)
    wiz._sign_in_classic()
    assert len(classic_calls) == 1
    assert "Bei AnkiCollab angemeldet" in wiz.summary
    assert wiz.current != "account"
    wiz.close()
    assert not wizard_mod._ACTIVE_PAIR_WORKERS


def test_collab_is_logged_in_prefers_local_has_stored_token(mock_mw, monkeypatch):
    from types import SimpleNamespace

    monkeypatch.setattr(engine, "addon_status", lambda _aid: "loaded")

    # Modern AnkiCollab: must use has_stored_token() and NEVER call is_logged_in()
    def _forbid_network_check():
        raise AssertionError("is_logged_in() must not be called when has_stored_token() exists")

    modern_auth = SimpleNamespace(
        auth_manager=SimpleNamespace(
            has_stored_token=lambda: True,
            is_logged_in=_forbid_network_check,
        )
    )
    monkeypatch.setattr(engine, "_module", lambda _aid, name: modern_auth if name == "auth_manager" else None)
    assert engine.collab_is_logged_in() is True

    # Legacy AnkiCollab without has_stored_token: falls back to is_logged_in()
    legacy_auth = SimpleNamespace(auth_manager=SimpleNamespace(is_logged_in=lambda: True))
    monkeypatch.setattr(engine, "_module", lambda _aid, name: legacy_auth if name == "auth_manager" else None)
    assert engine.collab_is_logged_in() is True


def test_collab_config_fallback_only_on_missing_config_manager(mock_mw, monkeypatch):
    from types import SimpleNamespace

    mock_mw.addonManager._configs[engine.ANKICOLLAB_ADDON_ID] = {"stale": True}

    # When config_manager exists and fails at runtime, do NOT fall back to addonManager
    broken_cm = SimpleNamespace(
        get_stored_config=lambda: (_ for _ in ()).throw(RuntimeError("no profile")),
        write_config=lambda _d: (_ for _ in ()).throw(RuntimeError("disk full")),
    )
    monkeypatch.setattr(engine, "_module", lambda _aid, name: broken_cm)
    assert engine._collab_read_config() == {}
    assert engine._collab_write_config({"new": True}) is False
    assert mock_mw.addonManager._configs[engine.ANKICOLLAB_ADDON_ID] == {"stale": True}

    # When config_manager is absent (ImportError), fall back to addonManager
    def _missing_mod(_aid, _name):
        raise ImportError("no config_manager")

    monkeypatch.setattr(engine, "_module", _missing_mod)
    assert engine._collab_read_config() == {"stale": True}
    assert engine._collab_write_config({"legacy": 1}) is True
    assert mock_mw.addonManager._configs[engine.ANKICOLLAB_ADDON_ID] == {"legacy": 1}


def test_collab_subscribe_pull_slot_and_cancellation(mock_mw, monkeypatch):
    from types import SimpleNamespace
    import aqt.operations as ops_mod
    import pytest

    stored: dict = {}
    slot_events: list[tuple] = []
    slot_available = {"ok": True}
    pull_result = {"value": ([{"deck_hash": "k1"}], "k1", False)}
    imported: list = []
    subscribed_counter: list[str] = []

    def _acquire():
        if not slot_available["ok"]:
            return None
        slot_events.append(("acquire", 7))
        return 7

    def _release(tok):
        slot_events.append(("release", tok))

    modules = {
        "config_manager": SimpleNamespace(
            get_stored_config=lambda: dict(stored),
            write_config=lambda d: (stored.clear(), stored.update(d)),
        ),
        "startup_sync": SimpleNamespace(
            acquire_pull_slot=_acquire,
            release_pull_slot=_release,
        ),
        "var_defs": SimpleNamespace(DEFAULT_PROTECTED_TAGS=["leech", "marked"]),
        "consent": SimpleNamespace(STATS_TIMESTAMP_KEY="last_stats_timestamp"),
        "identifier": SimpleNamespace(subscribe_to_deck=lambda k: subscribed_counter.append(k)),
        "import_manager": SimpleNamespace(
            async_start_pull=lambda k, silent: pull_result["value"],
            import_webresult=lambda res: imported.append(res),
        ),
    }
    monkeypatch.setattr(engine, "_module", lambda _aid, name: modules[name])

    class _SyncQueryOp:
        def __init__(self, parent, op, success):
            self._op = op
            self._success = success
            self._failure = None

        def failure(self, fn):
            self._failure = fn
            return self

        def with_progress(self, _label=""):
            return self

        def run_in_background(self):
            try:
                res = self._op(mock_mw.col)
            except Exception as exc:
                if self._failure:
                    self._failure(exc)
                return self
            self._success(res)
            return self

    monkeypatch.setattr(ops_mod, "QueryOp", _SyncQueryOp)

    # 1. Busy slot -> raises CollabPullBusyError without writing subscription config
    slot_available["ok"] = False
    with pytest.raises(engine.CollabPullBusyError):
        engine.collab_subscribe("k1")
    assert stored == {}

    # 2. Normal success -> acquires/releases slot, writes last_stats_timestamp, calls on_pulled(True)
    slot_available["ok"] = True
    pulled_outcomes: list[bool] = []
    engine.collab_subscribe("k1", on_pulled=pulled_outcomes.append, protected_extra=["CustomTag"])
    assert slot_events == [("acquire", 7), ("release", 7)]
    assert stored["k1"]["last_stats_timestamp"] == 0
    assert "CustomTag" in stored["k1"]["personal_tags"]
    assert subscribed_counter == ["k1"]
    assert pulled_outcomes == [True]

    # 3. User cancellation ((None, None, True)) -> calls on_cancelled, not on_pulled
    slot_events.clear()
    pulled_outcomes.clear()
    cancelled: list[bool] = []
    pull_result["value"] = (None, None, True)
    engine.collab_subscribe("k1", on_pulled=pulled_outcomes.append, on_cancelled=lambda: cancelled.append(True))
    assert slot_events == [("acquire", 7), ("release", 7)]
    assert cancelled == [True]
    assert pulled_outcomes == []


def test_run_startup_maintenance_respects_pull_on_startup_opt_out(mock_mw, monkeypatch):
    from src.projekt_anki_notetypes.onboarding import maintenance

    configure_calls = []
    monkeypatch.setattr(engine, "addon_status", lambda _aid: "loaded")
    monkeypatch.setattr(engine, "collab_get_settings", lambda: {"pull_on_startup": False})
    monkeypatch.setattr(engine, "collab_configure_settings", lambda **kw: configure_calls.append(kw) or True)

    done = []
    # Set manual mode so CollectionOp is skipped and test stays synchronous
    conf = maintenance.get_addon_conf()
    conf["auto_delete_marked_cards"] = "manual"
    conf["auto_sync_ankicollab_on_startup"] = True
    maintenance.write_addon_conf(conf)

    maintenance.run_startup_maintenance(lambda: done.append(True))
    assert done == [True]
    assert configure_calls == []


def test_collab_trigger_update_prefers_hooks_then_menu(monkeypatch):
    from types import SimpleNamespace

    monkeypatch.setattr(engine, "addon_status", lambda _aid: "loaded")
    called: list[str] = []

    modules = {
        "hooks": SimpleNamespace(async_update=lambda: called.append("hooks")),
        "menu": SimpleNamespace(async_update=lambda: called.append("menu")),
    }
    monkeypatch.setattr(engine, "_module", lambda _aid, name: modules[name])
    assert engine.collab_trigger_update() is True
    assert called == ["hooks"]

    # Fallback to menu when hooks lacks async_update
    called.clear()
    modules["hooks"] = SimpleNamespace()
    assert engine.collab_trigger_update() is True
    assert called == ["menu"]
