"""Automatische Update-Dokumentation ueber update.*-Entitaeten.

Beobachtet alle update.*-Entitaeten der Instanz und legt bei abgeschlossenen
Updates, Neuinstallationen und Deinstallationen automatisch Eintraege in den
Release Notes an.

Grundsaetze:
- Verglichen wird das Attribut installed_version mit einem persistierten
  Cache, nicht der on/off-Zustand: nur so faellt auch ein Update auf, das
  waehrend eines Neustarts installiert wurde.
- Der Cache wird erst beim Schreiben der Eintraege (Flush) nachgezogen. Geht
  vorher etwas schief, wird das Ereignis beim naechsten Lauf erneut erkannt.

Zeitverhalten:
- Im laufenden Betrieb wird gesammelt, bis LIVE_QUIET Sekunden lang kein
  weiteres Ereignis kommt, hoechstens aber LIVE_MAX_WAIT Sekunden. Mehrere
  Updates kurz hintereinander landen so in einem Durchgang und einer
  Benachrichtigung.
- Beim HA-Start wird STARTUP_DELAY Sekunden gewartet, weil Integrationen ihre
  Entitaeten erst nach und nach anlegen.
- Verschwindet eine Entitaet, ist sie aber noch in der Entity-Registry
  eingetragen, wurde ihre Integration meist nur neu geladen. Eine
  Deinstallation wird dann erst nach UNINSTALL_HOLD Sekunden dokumentiert.

Doppelte Eintraege werden auf drei Ebenen verhindert:
1. EINE gemeinsame Warteschlange, verschluesselt nach entity_id - dasselbe
   Ereignis kann nicht mehrfach in einem Durchgang landen, auch wenn es beim
   Hochfahren sowohl als state_changed-Event als auch beim Abgleich mit dem
   Cache auffaellt.
2. Gegenpruefung am Ende der Wartezeit: der aktuelle Entitaets-Zustand muss
   das vorgemerkte Ereignis noch bestaetigen.
3. Duplikat-Pruefung gegen die bereits im Ziel-Release vorhandenen Eintraege.
"""
from __future__ import annotations

import logging
import time
from collections.abc import Mapping
from typing import Any

from homeassistant.components import persistent_notification
from homeassistant.const import EVENT_HOMEASSISTANT_STARTED, EVENT_STATE_CHANGED, STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import CALLBACK_TYPE, CoreState, Event, HomeAssistant, State, callback
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.helpers.event import async_call_later
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .storage import ReleaseNotesStorage
from .texts import language_of, text
from .versioning import get_scheme, next_version

_LOGGER = logging.getLogger(__name__)

CACHE_STORAGE_VERSION = 1
CACHE_STORAGE_KEY = "release_notes_manager_update_cache"

LIVE_QUIET = 15  # Sekunden ohne weiteres Ereignis, dann wird geschrieben
LIVE_MAX_WAIT = 60  # spaetestens so lange nach dem ersten Ereignis eines Durchgangs
STARTUP_DELAY = 120  # ab EVENT_HOMEASSISTANT_STARTED
UNINSTALL_HOLD = 300  # Entitaet weg, aber noch in der Registry: so lange abwarten
DUE_TOLERANCE = 0.5  # Timer duerfen minimal zu frueh feuern

CATEGORY_UPDATE = {"id": "update", "key": "category_update", "color": "gray"}
CATEGORY_INTEGRATION = {"id": "integration", "key": "category_integration", "color": "blue-dark"}


@callback
def _is_relevant_state_change(event_data: Mapping[str, Any]) -> bool:
    """Vorfilter ohne Coroutine: nur update.*-Entitaeten mit moeglicher Versionsaenderung.

    Fortschritts-Events (in_progress, update_percentage) und alle anderen
    Domains werden hier verworfen, bevor ein Task entsteht.
    """
    if not event_data["entity_id"].startswith("update."):
        return False
    old_state: State | None = event_data.get("old_state")
    new_state: State | None = event_data.get("new_state")
    if old_state is None or new_state is None:
        return True
    return old_state.attributes.get("installed_version") != new_state.attributes.get("installed_version")


class UpdateTracker:
    """Verfolgt update.*-Entitaeten und dokumentiert Versionswechsel automatisch."""

    def __init__(self, hass: HomeAssistant, storage: ReleaseNotesStorage) -> None:
        self._hass = hass
        self._storage = storage
        self._cache_store: Store = Store(hass, CACHE_STORAGE_VERSION, CACHE_STORAGE_KEY)
        self._cache: dict[str, Any] = {"baseline_done": False, "entities": {}}

        # EINE Warteschlange fuer beide Erkennungswege (Live + HA-Start),
        # verschluesselt nach entity_id: pro Entitaet steht hoechstens ein
        # Ereignis an. Jedes Ereignis traegt seine Faelligkeit ("due",
        # time.monotonic()) und bei Deinstallationen "hold_until".
        self._pending: dict[str, dict[str, Any]] = {}
        self._batch_start: float | None = None
        self._flush_unsub: CALLBACK_TYPE | None = None
        self._flush_due: float | None = None

    @property
    def _language(self) -> str:
        """Language of the entries and notifications: follows Home Assistant."""
        return language_of(self._hass)

    async def async_setup(self) -> None:
        """Cache laden und Listener registrieren."""
        stored = await self._cache_store.async_load()
        if stored is not None:
            self._cache = stored

        self._hass.bus.async_listen(
            EVENT_STATE_CHANGED,
            self._async_handle_state_changed,
            event_filter=_is_relevant_state_change,
        )
        self._hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STARTED, self._async_handle_started)

        # Falls die Integration erst NACH dem HA-Start (neu) geladen wird,
        # feuert EVENT_HOMEASSISTANT_STARTED nicht mehr - dann sofort nachholen.
        # (hass.state ist waehrend der normalen Boot-Phase bereits "starting",
        # nicht erst "running" - deshalb explizit auf CoreState.running pruefen.)
        if self._hass.state == CoreState.running:
            await self._async_handle_started(None)

    # ------------------------------------------------------------------
    # HA-Start: Baseline-Seed ODER Diff gegen persistierten Cache
    # ------------------------------------------------------------------
    async def _async_handle_started(self, event: Event | None) -> None:
        if not self._storage.auto_update_docs:
            return

        current_entities = {
            state.entity_id: state for state in self._hass.states.async_all("update")
        }

        if not self._cache.get("baseline_done"):
            entities_cache = {
                entity_id: self._snapshot(state)
                for entity_id, state in current_entities.items()
            }
            self._cache = {"baseline_done": True, "entities": entities_cache}
            await self._cache_store.async_save(self._cache)
            _LOGGER.info(
                "Update-Tracker: Baseline mit %d Entitaeten angelegt, keine Eintraege erzeugt",
                len(entities_cache),
            )
            return

        cached_entities = self._cache.get("entities", {})
        due = time.monotonic() + STARTUP_DELAY
        queued = False

        # Deinstallation: im Cache, aber nicht mehr live vorhanden
        for entity_id, cached in cached_entities.items():
            if entity_id not in current_entities:
                self._queue(entity_id, self._uninstall_item(entity_id, cached, None), due, hold_until=due)
                queued = True

        # Neuinstallation / abgeschlossenes Update
        for entity_id, state in current_entities.items():
            item = await self._diff(entity_id, state, cached_entities.get(entity_id))
            if item is not None:
                self._queue(entity_id, item, due)
                queued = True

        if queued:
            _LOGGER.debug(
                "Update-Tracker: %d Ereignis(se) beim HA-Start vorgemerkt, Flush in %ds",
                len(self._pending), STARTUP_DELAY,
            )
            self._reschedule()

    # ------------------------------------------------------------------
    # Laufender Betrieb
    # ------------------------------------------------------------------
    async def _async_handle_state_changed(self, event: Event) -> None:
        if not self._storage.auto_update_docs:
            return

        entity_id: str = event.data["entity_id"]
        old_state: State | None = event.data.get("old_state")
        new_state: State | None = event.data.get("new_state")
        cached_entities = self._cache.get("entities", {})

        if new_state is None:
            cached = cached_entities.get(entity_id)
            if cached is not None:
                now = time.monotonic()
                self._queue(
                    entity_id,
                    self._uninstall_item(entity_id, cached, old_state),
                    self._live_due(now),
                    hold_until=now + UNINSTALL_HOLD,
                )
                self._reschedule()
            return

        if new_state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
            return

        # Entitaet ist (wieder) da: eine noch anstehende Deinstallations-Meldung
        # war nur ein kurzzeitiges Verschwinden (Reload der Integration) und
        # darf nicht dokumentiert werden.
        if self._pending.get(entity_id, {}).get("kind") == "uninstall":
            del self._pending[entity_id]
            self._reschedule()

        if (
            old_state is not None
            and old_state.attributes.get("installed_version") == new_state.attributes.get("installed_version")
        ):
            return

        item = await self._diff(entity_id, new_state, cached_entities.get(entity_id))
        if item is not None:
            self._queue(entity_id, item, self._live_due(time.monotonic()))
            self._reschedule()

    def _live_due(self, now: float) -> float:
        """Faelligkeit des laufenden Durchgangs: Ruhezeit, aber nicht ueber die Hoechstwartezeit.

        Alle bereits anstehenden Ereignisse werden auf denselben Zeitpunkt
        gelegt, damit sie gemeinsam geschrieben und gemeldet werden.
        """
        if self._batch_start is None:
            self._batch_start = now
        due = min(now + LIVE_QUIET, self._batch_start + LIVE_MAX_WAIT)
        for item in self._pending.values():
            item["due"] = due
        return due

    def _queue(
        self, entity_id: str, item: dict[str, Any], due: float, hold_until: float | None = None
    ) -> None:
        """Ereignis vormerken - pro Entitaet gewinnt immer das juengste."""
        item["due"] = due
        if hold_until is not None:
            item["hold_until"] = hold_until
        self._pending[entity_id] = item

    def _reschedule(self) -> None:
        """Den Timer auf die frueheste Faelligkeit der Warteschlange setzen."""
        next_due = min((item["due"] for item in self._pending.values()), default=None)
        if next_due == self._flush_due:
            return
        if self._flush_unsub is not None:
            self._flush_unsub()
            self._flush_unsub = None
        self._flush_due = next_due
        if next_due is not None:
            delay = max(0.0, next_due - time.monotonic())
            self._flush_unsub = async_call_later(self._hass, delay, self._async_flush_due)

    def _ready(self, item: dict[str, Any], now: float) -> bool:
        """Ist das Ereignis faellig? Haelt Deinstallationen zurueck, solange die Registry die Entitaet noch kennt."""
        if item["due"] > now + DUE_TOLERANCE:
            return False
        hold_until = item.get("hold_until")
        if (
            item["kind"] == "uninstall"
            and hold_until is not None
            and hold_until > now + DUE_TOLERANCE
            and er.async_get(self._hass).async_get(item["entity_id"]) is not None
        ):
            item["due"] = hold_until
            return False
        return True

    def _uninstall_item(
        self, entity_id: str, cached: dict[str, Any], old_state: State | None
    ) -> dict[str, Any]:
        return {
            "entity_id": entity_id,
            "title": cached.get("title") or (old_state.name if old_state else entity_id),
            "details": text(self._language, "uninstall", version=cached.get("installed_version") or "?"),
            "category": CATEGORY_INTEGRATION,
            "kind": "uninstall",
        }

    # ------------------------------------------------------------------
    # Diff-Logik - liefert das vorzumerkende Ereignis; den Cache aendert sie
    # nur im Sonderfall "Wert war noch unbekannt" (siehe Kommentar unten)
    # ------------------------------------------------------------------
    async def _diff(
        self,
        entity_id: str,
        state: State,
        cached: dict[str, Any] | None,
    ) -> dict[str, Any] | None:
        installed_version = state.attributes.get("installed_version")
        if installed_version is None:
            return None

        if cached is None:
            if not self._cache.get("baseline_done"):
                return None
            return {
                "entity_id": entity_id,
                "title": self._resolve_title(entity_id, state),
                "details": text(self._language, "install", version=installed_version),
                "category": CATEGORY_INTEGRATION,
                "kind": "install",
                "expected_version": installed_version,
            }

        cached_version = cached.get("installed_version")

        if cached_version is None:
            # Beim Baseline-Lauf hatte diese Entitaet noch keinen ersten
            # Datenabruf durchgefuehrt (installed_version war None). Der jetzt
            # erstmals bekannte Wert ist keine echte Versionsaenderung, nur ein
            # verspaetetes Nachtragen der Baseline - kein Eintrag, aber der
            # Cache muss sofort korrigiert werden (nicht erst beim Flush, da
            # sonst gar kein Flush fuer dieses Ereignis ausgeloest wird).
            self._cache.setdefault("entities", {})[entity_id] = self._snapshot(state)
            await self._cache_store.async_save(self._cache)
            return None

        if cached_version != installed_version:
            return {
                "entity_id": entity_id,
                "title": self._resolve_title(entity_id, state),
                "details": f"{cached_version} → {installed_version}",
                "category": CATEGORY_UPDATE,
                "kind": "update",
                "expected_version": installed_version,
            }

        return None

    def _snapshot(self, state: State) -> dict[str, Any]:
        return {
            "installed_version": state.attributes.get("installed_version"),
            "latest_version": state.attributes.get("latest_version"),
            "title": self._resolve_title(state.entity_id, state),
        }

    def _resolve_title(self, entity_id: str, state: State) -> str:
        ent_reg = er.async_get(self._hass)
        entry = ent_reg.async_get(entity_id)
        if entry is not None and entry.device_id is not None:
            device = dr.async_get(self._hass).async_get(entry.device_id)
            if device is not None:
                device_name = device.name_by_user or device.name or state.name
                # Mehrere update-Entitaeten am selben Geraet (z.B. Synology DSM
                # + Pakete): "Geraet - Entitaet" fuer eindeutige Zuordnung.
                siblings = [
                    e
                    for e in er.async_entries_for_device(ent_reg, entry.device_id)
                    if e.domain == "update"
                ]
                if len(siblings) > 1:
                    entity_name = entry.name or entry.original_name
                    if not entity_name:
                        entity_name = state.name or entity_id
                        if device_name and entity_name.startswith(f"{device_name} "):
                            entity_name = entity_name[len(device_name) + 1:]
                    return f"{device_name} - {entity_name}"
                return device_name
        return state.attributes.get("title") or state.name

    # ------------------------------------------------------------------
    # Flush
    # ------------------------------------------------------------------
    async def _async_flush_due(self, _now: Any = None) -> None:
        self._flush_unsub = None
        self._flush_due = None
        now = time.monotonic()
        ready = {
            entity_id: item for entity_id, item in self._pending.items() if self._ready(item, now)
        }
        for entity_id in ready:
            del self._pending[entity_id]
        if ready:
            self._batch_start = None
        self._reschedule()
        if not ready:
            return
        try:
            await self._flush(list(ready.values()))
        except Exception:
            _LOGGER.exception("Update-Tracker: Eintraege konnten nicht geschrieben werden")

    def _confirm(self, item: dict[str, Any]) -> bool:
        """Gegenpruefung am Ende der Wartezeit gegen den aktuellen Zustand.

        Faengt Ereignisse ab, die sich zwischenzeitlich erledigt haben - etwa
        eine Integration, die beim HA-Start noch nicht geladen war und deshalb
        faelschlich als Deinstallation vorgemerkt wurde.
        """
        state = self._hass.states.get(item["entity_id"])

        if item["kind"] == "uninstall":
            if state is not None:
                _LOGGER.debug(
                    "Update-Tracker: %s ist wieder vorhanden, Deinstallation verworfen",
                    item["entity_id"],
                )
                return False
            return True

        if state is None:
            _LOGGER.debug(
                "Update-Tracker: %s existiert nicht mehr, Eintrag verworfen", item["entity_id"]
            )
            return False

        expected = item.get("expected_version")
        if expected is not None and state.attributes.get("installed_version") != expected:
            _LOGGER.debug(
                "Update-Tracker: %s meldet inzwischen eine andere Version, Eintrag verworfen",
                item["entity_id"],
            )
            return False
        return True

    async def _flush(self, pending: list[dict[str, Any]]) -> None:
        pending = [item for item in pending if self._confirm(item)]
        if not pending:
            return

        cache_entities = dict(self._cache.get("entities", {}))
        notification_lines: list[str] = []
        target_version = ""

        def apply(data: dict[str, Any]) -> bool:
            nonlocal target_version
            categories = data.setdefault("categories", [])
            releases = data.setdefault("releases", [])
            release, release_created = self._resolve_target_release(
                releases, data.get("knownIssues", []), get_scheme(data.get("settings"))
            )
            target_version = release["version"]

            for item in pending:
                category_id = self._resolve_or_create_category(
                    categories,
                    item["category"]["id"],
                    text(self._language, item["category"]["key"]),
                    item["category"]["color"],
                )

                # Letzte Absicherung: identischer Eintrag schon im Ziel-Release?
                # Der Cache wird trotzdem nachgezogen, sonst wuerde dasselbe
                # Ereignis bei jedem weiteren Durchlauf erneut erkannt.
                if self._entry_exists(release, item["title"], item["details"], category_id):
                    _LOGGER.info(
                        "Update-Tracker: Eintrag '%s: %s' existiert bereits in Release %s, uebersprungen",
                        item["title"], item["details"], release["version"],
                    )
                else:
                    entry_id = int(time.time() * 1000) + len(release["changes"])
                    release["changes"].insert(0, {
                        "id": entry_id,
                        "title": item["title"],
                        "details": item["details"],
                        "category": category_id,
                    })
                    notification_lines.append(f"- {item['title']}: {item['details']}")

                # Cache-Mutation erst jetzt, beim erfolgreichen Flush (Idempotenz-Prinzip)
                if item["kind"] == "uninstall":
                    cache_entities.pop(item["entity_id"], None)
                else:
                    state = self._hass.states.get(item["entity_id"])
                    if state is not None:
                        cache_entities[item["entity_id"]] = self._snapshot(state)

            # Wurde ausschliesslich wegen Duplikaten nichts geschrieben, darf kein
            # leeres Release zurueckbleiben - und es muss gar nicht gespeichert werden.
            if release_created and not release["changes"]:
                releases.remove(release)
            return bool(notification_lines)

        await self._storage.async_update(apply)

        self._cache = {"baseline_done": True, "entities": cache_entities}
        await self._cache_store.async_save(self._cache)

        if not notification_lines:
            return

        _LOGGER.info(
            "Update-Tracker: %d Eintrag/Eintraege in Release %s dokumentiert",
            len(notification_lines), target_version,
        )
        self._notify(target_version, notification_lines)

    def _entry_exists(
        self, release: dict[str, Any], title: str, details: str, category_id: str
    ) -> bool:
        return any(
            change.get("title") == title
            and change.get("details") == details
            and change.get("category") == category_id
            for change in release.get("changes", [])
        )

    def _resolve_target_release(
        self, releases: list[dict[str, Any]], known_issues: list[dict[str, Any]], scheme: str
    ) -> tuple[dict[str, Any], bool]:
        """Ziel-Release liefern; zweiter Rueckgabewert: wurde es neu angelegt?

        Existiert fuer heute schon ein Release, bekommt es die Eintraege und es
        wird keine neue Version vergeben. Sonst richtet sich die Nummer nach dem
        gewaehlten Versionsschema (siehe versioning.py). "Heute" gilt in der
        Zeitzone von Home Assistant, nicht in der des Systems.
        """
        now = dt_util.now()
        today = now.strftime("%Y-%m-%d")

        for release in releases:
            if release.get("date") == today:
                release.setdefault("changes", [])
                release.setdefault("features", [])
                release.setdefault("knownIssues", [])
                return release, False

        version = next_version(scheme, (release.get("version", "") for release in releases), now.date())

        # Wie bei manueller Release-Erstellung (createNewRelease() im Admin-
        # Dashboard): offene bekannte Fehler werden als Vorschlag uebernommen.
        inherited_issues = [
            {**issue, "inheritedFrom": True}
            for issue in known_issues
            if issue.get("status") != "resolved"
        ]

        new_release = {
            "id": int(time.time() * 1000),
            "version": version,
            "name": "",
            "date": today,
            "features": [],
            "changes": [],
            "knownIssues": inherited_issues,
            "comments": "",
        }
        releases.insert(0, new_release)
        return new_release, True

    def _resolve_or_create_category(
        self, categories: list[dict[str, str]], candidate_id: str, candidate_label: str, color: str
    ) -> str:
        for category in categories:
            if category.get("id") == candidate_id:
                return category["id"]
        for category in categories:
            if (category.get("label") or "").strip().lower() == candidate_label.strip().lower():
                return category["id"]
        categories.append({"id": candidate_id, "label": candidate_label, "color": color})
        return candidate_id

    def _notify(self, version: str, lines: list[str]) -> None:
        persistent_notification.async_create(
            self._hass,
            text(self._language, "notification_message", version=version, lines="\n".join(lines)),
            title=text(self._language, "notification_title"),
            # Millisekunden: zwei Benachrichtigungen innerhalb derselben
            # Sekunde haetten sonst dieselbe ID und wuerden sich gegenseitig
            # ueberschreiben (eine Doppelung waere dadurch unsichtbar).
            notification_id=f"release_notes_manager_update_{int(time.time() * 1000)}",
        )


async def async_setup_update_tracker(hass: HomeAssistant, storage: ReleaseNotesStorage) -> None:
    """Automatische Update-Dokumentation einrichten."""
    tracker = UpdateTracker(hass, storage)
    await tracker.async_setup()
