"""Titel der automatischen Eintraege: Geraet bzw. "Geraet - Entitaet"."""
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

DEVICE_ID = "dev1"


def ent(entity_id, device_id=DEVICE_ID, name=None, original_name=None):
    return SimpleNamespace(
        entity_id=entity_id,
        domain=entity_id.split(".")[0],
        device_id=device_id,
        name=name,
        original_name=original_name,
    )


def make_tracker(load_module, monkeypatch, entities, device=None):
    module = load_module("update_tracker")
    registry = {e.entity_id: e for e in entities}

    # Die Registry-Module komplett ersetzen (statt Attribute des MagicMock-
    # Platzhalters zu patchen): unabhaengig davon, welche Attribute der
    # Platzhalter je nach Python-Version bereitstellt.
    ent_reg = SimpleNamespace(async_get=registry.get)
    monkeypatch.setattr(
        module,
        "er",
        SimpleNamespace(
            async_get=lambda hass: ent_reg,
            async_entries_for_device=lambda reg, device_id: [
                e for e in registry.values() if e.device_id == device_id
            ],
        ),
    )

    if device is None:
        device = SimpleNamespace(name="ATN-Netdrive", name_by_user=None)
    dev_reg = SimpleNamespace(async_get=lambda did: device if did == DEVICE_ID else None)
    monkeypatch.setattr(module, "dr", SimpleNamespace(async_get=lambda hass: dev_reg))

    return module.UpdateTracker(MagicMock(), MagicMock())


def state(name, title=None):
    return SimpleNamespace(name=name, attributes={"title": title} if title else {})


def test_single_update_entity_uses_plain_device_name(load_module, monkeypatch):
    entities = [
        ent("update.dsm", original_name="DSM-Update"),
        ent("sensor.temp"),
        ent("switch.led"),
    ]
    tracker = make_tracker(load_module, monkeypatch, entities)
    assert tracker._resolve_title("update.dsm", state("ATN-Netdrive DSM-Update")) == "ATN-Netdrive"


def test_several_update_entities_use_device_and_entity(load_module, monkeypatch):
    entities = [
        ent("update.dsm", original_name="DSM-Update"),
        ent("update.hyper_backup", original_name="Hyper Backup-Update"),
    ]
    tracker = make_tracker(load_module, monkeypatch, entities)
    assert tracker._resolve_title("update.dsm", state("x")) == "ATN-Netdrive - DSM-Update"
    assert tracker._resolve_title("update.hyper_backup", state("x")) == "ATN-Netdrive - Hyper Backup-Update"


def test_user_renamed_entity_wins_over_original_name(load_module, monkeypatch):
    entities = [
        ent("update.dsm", name="NAS-System", original_name="DSM-Update"),
        ent("update.photos", original_name="Synology Photos-Update"),
    ]
    tracker = make_tracker(load_module, monkeypatch, entities)
    assert tracker._resolve_title("update.dsm", state("x")) == "ATN-Netdrive - NAS-System"


def test_device_renamed_by_user_is_used(load_module, monkeypatch):
    device = SimpleNamespace(name="ATN-Netdrive", name_by_user="Mein NAS")
    entities = [ent("update.a", original_name="A-Update"), ent("update.b", original_name="B-Update")]
    tracker = make_tracker(load_module, monkeypatch, entities, device)
    assert tracker._resolve_title("update.a", state("x")) == "Mein NAS - A-Update"


def test_falls_back_to_friendly_name_without_device_prefix(load_module, monkeypatch):
    entities = [ent("update.a"), ent("update.b")]
    tracker = make_tracker(load_module, monkeypatch, entities)
    assert tracker._resolve_title("update.a", state("ATN-Netdrive DSM-Update")) == "ATN-Netdrive - DSM-Update"
    assert tracker._resolve_title("update.a", state("Anderer Name")) == "ATN-Netdrive - Anderer Name"


def test_update_entities_of_other_devices_do_not_count(load_module, monkeypatch):
    entities = [
        ent("update.dsm", original_name="DSM-Update"),
        ent("update.other", device_id="dev2", original_name="Other-Update"),
    ]
    tracker = make_tracker(load_module, monkeypatch, entities)
    assert tracker._resolve_title("update.dsm", state("x")) == "ATN-Netdrive"


def test_entity_without_device_keeps_title_attribute(load_module, monkeypatch):
    entities = [ent("update.core", device_id=None)]
    tracker = make_tracker(load_module, monkeypatch, entities)
    assert tracker._resolve_title("update.core", state("Core Update", title="Home Assistant Core")) == "Home Assistant Core"
    assert tracker._resolve_title("update.core", state("Core Update")) == "Core Update"


def test_entity_not_in_registry_keeps_title_attribute(load_module, monkeypatch):
    tracker = make_tracker(load_module, monkeypatch, [])
    assert tracker._resolve_title("update.ghost", state("Ghost", title="Titel")) == "Titel"
