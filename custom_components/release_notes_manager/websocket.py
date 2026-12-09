"""Websocket-Befehle für Dashboard-Karte und Admin-Interface.

Alle Befehle laufen über die angemeldete Verbindung des HA-Frontends. Lesen
dürfen alle angemeldeten Benutzer (Karte), Laden und Speichern im
Admin-Interface nur Administratoren.
"""
from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.loader import async_get_integration
from homeassistant.util.hass_dict import HassKey

from .const import DOMAIN, SIGNAL_DATA_UPDATED
from .schema import DATA_SCHEMA
from .storage import ReleaseNotesStorage, RevisionConflict

DATA_STORAGE: HassKey[ReleaseNotesStorage] = HassKey(DOMAIN)

WS_DATA = f"{DOMAIN}/data"
WS_SUBSCRIBE = f"{DOMAIN}/subscribe"
WS_ADMIN_LOAD = f"{DOMAIN}/admin/load"
WS_ADMIN_SAVE = f"{DOMAIN}/admin/save"

ERR_CONFLICT = "conflict"


@callback
def async_register_websocket_commands(hass: HomeAssistant) -> None:
    """Register the websocket commands of the card and the admin interface."""
    websocket_api.async_register_command(hass, ws_data)
    websocket_api.async_register_command(hass, ws_subscribe)
    websocket_api.async_register_command(hass, ws_admin_load)
    websocket_api.async_register_command(hass, ws_admin_save)


def _card_data(data: dict[str, Any]) -> dict[str, Any]:
    """Return the part of the stored data the card displays."""
    return {
        "releases": data.get("releases", []),
        "categories": data.get("categories", []),
        "lastUpdate": data.get("lastUpdate"),
    }


@websocket_api.websocket_command({vol.Required("type"): WS_DATA})
@callback
def ws_data(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Send releases and categories."""
    connection.send_result(msg["id"], _card_data(hass.data[DATA_STORAGE].data))


@websocket_api.websocket_command({vol.Required("type"): WS_SUBSCRIBE})
@callback
def ws_subscribe(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Send an event with the new revision after every save."""

    @callback
    def forward(revision: int) -> None:
        connection.send_message(
            websocket_api.event_message(msg["id"], {"updated": True, "revision": revision})
        )

    connection.subscriptions[msg["id"]] = async_dispatcher_connect(
        hass, SIGNAL_DATA_UPDATED, forward
    )
    connection.send_result(msg["id"])


@websocket_api.websocket_command({vol.Required("type"): WS_ADMIN_LOAD})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_admin_load(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Send all data, its revision and the version of the integration."""
    storage = hass.data[DATA_STORAGE]
    integration = await async_get_integration(hass, DOMAIN)
    data = {key: value for key, value in storage.data.items() if key != "revision"}
    connection.send_result(
        msg["id"],
        {"data": data, "revision": storage.revision, "version": str(integration.version)},
    )


@websocket_api.websocket_command(
    {
        vol.Required("type"): WS_ADMIN_SAVE,
        vol.Required("revision"): int,
        vol.Required("data"): dict,
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_admin_save(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Replace all data if nobody else saved since the given revision."""
    try:
        data = DATA_SCHEMA(msg["data"])
    except vol.Invalid as err:
        connection.send_error(
            msg["id"], websocket_api.ERR_INVALID_FORMAT, f"Invalid data: {err}"
        )
        return

    try:
        revision = await hass.data[DATA_STORAGE].async_replace(data, msg["revision"])
    except RevisionConflict:
        connection.send_error(
            msg["id"], ERR_CONFLICT, "The data was changed in the meantime"
        )
        return
    connection.send_result(msg["id"], {"revision": revision})
