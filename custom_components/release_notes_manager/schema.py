"""Prüfung der Daten, die das Admin-Interface speichern will.

Die Prüfung sichert Typen und Längen ab. Unbekannte Zusatzfelder bleiben
erhalten, damit ältere oder neuere Datenstände nicht beschädigt werden.
Schutz vor Skript-Einschleusung leisten die Oberflächen selbst (sie maskieren
jeden Wert beim Anzeigen); diese Prüfung begrenzt nur, was gespeichert wird.
"""
from __future__ import annotations

import voluptuous as vol

MAX_SHORT = 500
MAX_LONG = 20_000
MAX_ID = 100


def _text(max_len: int) -> vol.All:
    return vol.All(str, vol.Length(max=max_len))


def _optional_text(max_len: int) -> vol.Any:
    return vol.Any(None, _text(max_len))


# Zeitstempel-IDs (Date.now()); ganze Zahlen auch als Text werden umgewandelt
ITEM_ID = vol.All(vol.Coerce(int), vol.Range(min=0))
CATEGORY_ID = _text(MAX_ID)

ITEM_SCHEMA = vol.Schema(
    {
        vol.Required("id"): ITEM_ID,
        vol.Optional("title"): _optional_text(MAX_SHORT),
        vol.Optional("details"): _optional_text(MAX_LONG),
        vol.Optional("category"): vol.Any(None, CATEGORY_ID),
    },
    extra=vol.ALLOW_EXTRA,
)

ISSUE_SCHEMA = ITEM_SCHEMA.extend(
    {
        vol.Optional("status"): vol.Any(None, vol.In(["open", "resolved"])),
        vol.Optional("resolvedInVersion"): _optional_text(MAX_SHORT),
        vol.Optional("resolution"): _optional_text(MAX_LONG),
        vol.Optional("inheritedFrom"): bool,
    }
)

RELEASE_SCHEMA = vol.Schema(
    {
        vol.Required("id"): ITEM_ID,
        vol.Optional("version"): _optional_text(MAX_ID),
        vol.Optional("name"): _optional_text(MAX_SHORT),
        vol.Optional("date"): _optional_text(32),
        vol.Optional("features"): [ITEM_SCHEMA],
        vol.Optional("changes"): [ITEM_SCHEMA],
        vol.Optional("knownIssues"): [ISSUE_SCHEMA],
        vol.Optional("comments"): _optional_text(MAX_LONG),
    },
    extra=vol.ALLOW_EXTRA,
)

CATEGORY_SCHEMA = vol.Schema(
    {
        vol.Required("id"): CATEGORY_ID,
        vol.Optional("label"): _optional_text(MAX_SHORT),
        vol.Optional("color"): _optional_text(MAX_ID),
    },
    extra=vol.ALLOW_EXTRA,
)

SETTINGS_SCHEMA = vol.Schema(
    {
        vol.Optional("autoUpdateDocs"): bool,
        vol.Optional("versionScheme"): vol.In(["calver", "semver"]),
        vol.Optional("versionPrefill"): bool,
    },
    extra=vol.ALLOW_EXTRA,
)

DATA_SCHEMA = vol.Schema(
    {
        vol.Required("releases"): [RELEASE_SCHEMA],
        vol.Optional("knownIssues", default=list): [ISSUE_SCHEMA],
        vol.Optional("categories", default=list): [CATEGORY_SCHEMA],
        vol.Optional("settings", default=dict): SETTINGS_SCHEMA,
        vol.Optional("lastUpdate"): _optional_text(64),
        # Die Revision vergibt ausschließlich der Server
        vol.Remove("revision"): object,
    },
    extra=vol.ALLOW_EXTRA,
)
