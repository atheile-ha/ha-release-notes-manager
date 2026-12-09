"""Datenhaltung des Release Notes Managers im Home-Assistant-Storage.

Die Daten werden beim Start einmal geladen und danach im Speicher gehalten.
Jedes Speichern erhöht eine Revision. Das Admin-Interface schickt die Revision
mit, auf der seine Änderung beruht; hat inzwischen jemand anderes gespeichert
(etwa die automatische Update-Dokumentation), wird das Speichern mit
RevisionConflict abgelehnt statt dessen Einträge zu überschreiben.
"""
from __future__ import annotations

import asyncio
import copy
import logging
from collections.abc import Callable
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.storage import Store

from .const import SIGNAL_DATA_UPDATED
from .texts import default_categories, language_of

_LOGGER = logging.getLogger(__name__)

STORAGE_VERSION = 1
STORAGE_KEY = "release_notes_manager"


class RevisionConflict(Exception):
    """Die Daten wurden seit dem Laden durch den Aufrufer geändert."""


class ReleaseNotesStorage:
    """Persistenz mit Zwischenspeicher, Revision und Schreibsperre."""

    def __init__(self, hass: HomeAssistant) -> None:
        self._hass = hass
        self._store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, STORAGE_KEY)
        self._data: dict[str, Any] = {}
        self._lock = asyncio.Lock()

    async def async_initialize(self) -> None:
        """Gespeicherte Daten einmalig laden, sonst mit Standardwerten beginnen."""
        stored = await self._store.async_load()
        self._data = stored if isinstance(stored, dict) else self._default_data()
        self._data.setdefault("revision", 0)

    @property
    def data(self) -> dict[str, Any]:
        """Aktueller Stand zum Lesen. Nicht verändern - dafür async_update verwenden."""
        return self._data

    @property
    def revision(self) -> int:
        return int(self._data.get("revision", 0))

    @property
    def auto_update_docs(self) -> bool:
        return bool(self._data.get("settings", {}).get("autoUpdateDocs", True))

    async def async_replace(self, data: dict[str, Any], expected_revision: int) -> int:
        """Alle Daten ersetzen (Admin-Interface); liefert die neue Revision."""
        async with self._lock:
            if expected_revision != self.revision:
                raise RevisionConflict
            return await self._async_write(dict(data))

    async def async_update(self, mutate: Callable[[dict[str, Any]], bool]) -> int | None:
        """Eine Kopie der Daten verändern und speichern (Update-Tracker).

        mutate gibt False zurück, wenn nichts gespeichert werden soll. Liefert
        die neue Revision oder None, wenn nicht gespeichert wurde.
        """
        async with self._lock:
            data = copy.deepcopy(self._data)
            if not mutate(data):
                return None
            return await self._async_write(data)

    async def _async_write(self, data: dict[str, Any]) -> int:
        revision = self.revision + 1
        data["revision"] = revision
        await self._store.async_save(data)
        self._data = data
        _LOGGER.debug("Daten gespeichert (Revision %d)", revision)
        async_dispatcher_send(self._hass, SIGNAL_DATA_UPDATED, revision)
        return revision

    def _default_data(self) -> dict[str, Any]:
        return {
            "releases": [],
            "knownIssues": [],
            "categories": self._get_default_categories(),
            "settings": self._get_default_settings(),
        }

    def _get_default_categories(self) -> list[dict[str, str]]:
        """Get default categories in the language of Home Assistant."""
        return default_categories(language_of(self._hass))

    def _get_default_settings(self) -> dict[str, Any]:
        """Get default settings."""
        return {
            "autoUpdateDocs": True,
            # Versionsschema fuer neue Releases: "calver" (YYYY.MM.ZZ) oder "semver" (xx.yy.zz)
            "versionScheme": "calver",
            # Nur calver: Version beim manuellen Anlegen eines Releases vorausfuellen
            "versionPrefill": False,
        }
