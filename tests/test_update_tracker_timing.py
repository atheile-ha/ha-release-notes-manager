"""Zeitverhalten der Update-Erfassung: sammeln, aber zuegig schreiben."""
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest


class Clock:
    def __init__(self):
        self.now = 1000.0

    def monotonic(self):
        return self.now


@pytest.fixture
def env(load_module, monkeypatch):
    module = load_module("update_tracker")
    clock = Clock()
    monkeypatch.setattr(module, "time", SimpleNamespace(monotonic=clock.monotonic, time=lambda: clock.now))
    timers = []

    def call_later(hass, delay, action):
        timer = {"delay": delay, "cancelled": False}
        timers.append(timer)
        return lambda: timer.update(cancelled=True)

    monkeypatch.setattr(module, "async_call_later", call_later)
    registry = {}
    monkeypatch.setattr(module, "er", SimpleNamespace(async_get=lambda hass: SimpleNamespace(async_get=registry.get)))
    tracker = module.UpdateTracker(MagicMock(), MagicMock())
    return SimpleNamespace(module=module, tracker=tracker, clock=clock, timers=timers, registry=registry)


def item(entity_id, kind="update"):
    return {"entity_id": entity_id, "kind": kind, "title": entity_id, "details": "", "category": {}}


def active(timers):
    return [t for t in timers if not t["cancelled"]]


def test_a_single_update_is_written_after_the_quiet_period(env):
    t = env.tracker
    t._queue("update.a", item("update.a"), t._live_due(env.clock.now))
    t._reschedule()
    assert [x["delay"] for x in active(env.timers)] == [env.module.LIVE_QUIET]


def test_updates_close_together_share_one_flush(env):
    t, m = env.tracker, env.module
    t._queue("update.a", item("update.a"), t._live_due(env.clock.now))
    t._reschedule()
    env.clock.now += 10
    t._queue("update.b", item("update.b"), t._live_due(env.clock.now))
    t._reschedule()
    # Der zweite Eintrag verschiebt den gemeinsamen Termin, beide sind gleich faellig
    assert {p["due"] for p in t._pending.values()} == {env.clock.now + m.LIVE_QUIET}
    assert len(active(env.timers)) == 1


def test_a_steady_stream_is_written_after_the_maximum_wait(env):
    t, m = env.tracker, env.module
    start = env.clock.now
    for n in range(10):
        t._queue(f"update.{n}", item(f"update.{n}"), t._live_due(env.clock.now))
        env.clock.now += m.LIVE_QUIET - 1
    assert max(p["due"] for p in t._pending.values()) == start + m.LIVE_MAX_WAIT


def test_uninstall_waits_while_the_entity_is_still_registered(env):
    t, m = env.tracker, env.module
    now = env.clock.now
    pending = item("update.gone", "uninstall")
    t._queue("update.gone", pending, t._live_due(now), hold_until=now + m.UNINSTALL_HOLD)
    env.registry["update.gone"] = object()
    env.clock.now += m.LIVE_QUIET
    assert t._ready(pending, env.clock.now) is False
    assert pending["due"] == now + m.UNINSTALL_HOLD


def test_uninstall_is_written_quickly_once_the_registry_entry_is_gone(env):
    t, m = env.tracker, env.module
    now = env.clock.now
    pending = item("update.gone", "uninstall")
    t._queue("update.gone", pending, t._live_due(now), hold_until=now + m.UNINSTALL_HOLD)
    env.clock.now += m.LIVE_QUIET
    assert t._ready(pending, env.clock.now) is True


def test_event_filter_drops_progress_events_and_other_domains(env):
    f = env.module._is_relevant_state_change

    def state(version):
        return SimpleNamespace(attributes={"installed_version": version})

    assert f({"entity_id": "light.x", "old_state": None, "new_state": state("1")}) is False
    assert f({"entity_id": "update.x", "old_state": state("1"), "new_state": state("1")}) is False
    assert f({"entity_id": "update.x", "old_state": state("1"), "new_state": state("2")}) is True
    assert f({"entity_id": "update.x", "old_state": state("1"), "new_state": None}) is True
    assert f({"entity_id": "update.x", "old_state": None, "new_state": state("1")}) is True
