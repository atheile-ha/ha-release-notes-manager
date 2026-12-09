"""Auslieferung des Admin-Interfaces unter /release-notes/release-notes.html.

Die Seite selbst enthält keine Daten: sie lädt und speichert alles über die
angemeldete Websocket-Verbindung von Home Assistant (siehe websocket.py), mit
Administratorrechten. Deshalb darf die HTML-Datei ohne Anmeldung ausgeliefert
werden - ein iframe kann beim Laden kein Token mitsenden.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

from aiohttp import web
from homeassistant.components.http import HomeAssistantView
from homeassistant.core import HomeAssistant

from .const import ADMIN_PAGE_FILENAME


class ReleaseNotesPageView(HomeAssistantView):
    """Liefert die Admin-Seite mit ETag aus; der Browser fragt bei jedem Aufruf nach."""

    url = "/release-notes/{filename}"
    name = "release_notes_manager:page"
    requires_auth = False

    def __init__(self, hass: HomeAssistant) -> None:
        self._hass = hass
        self._path = Path(__file__).parent / ADMIN_PAGE_FILENAME
        # Die Datei ändert sich nur mit einem Update der Integration, und das
        # verlangt einen Neustart: einmal lesen genügt.
        self._body: bytes | None = None
        self._etag = ""

    async def get(self, request: web.Request, filename: str) -> web.Response:
        if filename != ADMIN_PAGE_FILENAME:
            raise web.HTTPNotFound
        if self._body is None:
            self._body = await self._hass.async_add_executor_job(self._path.read_bytes)
            self._etag = '"' + hashlib.sha256(self._body).hexdigest()[:16] + '"'
        headers = {
            "Cache-Control": "no-cache",
            "ETag": self._etag,
            # Nur innerhalb von Home Assistant einbetten
            "X-Frame-Options": "SAMEORIGIN",
            "Content-Security-Policy": "frame-ancestors 'self'",
            "X-Content-Type-Options": "nosniff",
            "Referrer-Policy": "same-origin",
        }
        if request.headers.get("If-None-Match") == self._etag:
            return web.Response(status=304, headers=headers)
        return web.Response(
            body=self._body, content_type="text/html", charset="utf-8", headers=headers
        )
