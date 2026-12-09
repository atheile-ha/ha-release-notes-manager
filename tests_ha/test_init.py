"""Einrichtung, Admin-Seite, Seitenleiste und Websocket-Befehle."""
from homeassistant.components.frontend import DATA_PANELS
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component

from custom_components.release_notes_manager.const import DOMAIN, PANEL_URL_PATH


async def setup(hass: HomeAssistant) -> None:
    assert await async_setup_component(hass, DOMAIN, {DOMAIN: {}})
    await hass.async_block_till_done()


async def test_panel_is_admin_only(hass: HomeAssistant) -> None:
    await setup(hass)
    panel = hass.data[DATA_PANELS][PANEL_URL_PATH]
    assert panel.require_admin is True
    assert panel.config == {"url": "/release-notes/release-notes.html"}


async def test_admin_page_is_served_with_security_headers(hass: HomeAssistant, hass_client_no_auth) -> None:
    await setup(hass)
    client = await hass_client_no_auth()

    response = await client.get("/release-notes/release-notes.html")
    assert response.status == 200
    assert response.headers["X-Frame-Options"] == "SAMEORIGIN"
    assert "frame-ancestors 'self'" in response.headers["Content-Security-Policy"]
    etag = response.headers["ETag"]

    response = await client.get("/release-notes/release-notes.html", headers={"If-None-Match": etag})
    assert response.status == 304

    assert (await client.get("/release-notes/manifest.json")).status == 404


async def test_old_rest_api_is_gone(hass: HomeAssistant, hass_client_no_auth) -> None:
    await setup(hass)
    client = await hass_client_no_auth()
    for path in ("/api/release_notes_manager/data", "/api/release_notes_manager/version"):
        assert (await client.get(path)).status in (401, 404)
        assert (await client.post(path, json={"data": "{}"})).status in (401, 404, 405)


async def test_admin_load_and_save(hass: HomeAssistant, hass_ws_client) -> None:
    await setup(hass)
    ws = await hass_ws_client(hass)

    await ws.send_json_auto_id({"type": f"{DOMAIN}/admin/load"})
    loaded = (await ws.receive_json())["result"]
    assert loaded["revision"] == 0
    assert loaded["data"]["categories"]
    assert loaded["version"]

    data = {**loaded["data"], "releases": [{"id": 1, "version": "1.0.0", "date": "2026-10-28", "features": [], "changes": [], "knownIssues": []}]}
    await ws.send_json_auto_id({"type": f"{DOMAIN}/admin/save", "revision": 0, "data": data})
    saved = await ws.receive_json()
    assert saved["success"], saved
    assert saved["result"]["revision"] == 1

    # Veralteter Stand wird abgelehnt statt fremde Änderungen zu überschreiben
    await ws.send_json_auto_id({"type": f"{DOMAIN}/admin/save", "revision": 0, "data": data})
    conflict = await ws.receive_json()
    assert not conflict["success"]
    assert conflict["error"]["code"] == "conflict"

    # Card sieht den neuen Stand
    await ws.send_json_auto_id({"type": f"{DOMAIN}/data"})
    card = (await ws.receive_json())["result"]
    assert [r["version"] for r in card["releases"]] == ["1.0.0"]


async def test_admin_save_rejects_invalid_data(hass: HomeAssistant, hass_ws_client) -> None:
    await setup(hass)
    ws = await hass_ws_client(hass)
    await ws.send_json_auto_id(
        {"type": f"{DOMAIN}/admin/save", "revision": 0, "data": {"releases": [{"id": "x');alert(1)//"}]}}
    )
    response = await ws.receive_json()
    assert not response["success"]
    assert response["error"]["code"] == "invalid_format"


async def test_non_admin_can_read_the_card_but_not_the_admin_data(
    hass: HomeAssistant, hass_ws_client, hass_read_only_access_token
) -> None:
    await setup(hass)
    ws = await hass_ws_client(hass, hass_read_only_access_token)

    await ws.send_json_auto_id({"type": f"{DOMAIN}/data"})
    assert (await ws.receive_json())["success"]

    for message in (
        {"type": f"{DOMAIN}/admin/load"},
        {"type": f"{DOMAIN}/admin/save", "revision": 0, "data": {"releases": []}},
    ):
        await ws.send_json_auto_id(message)
        response = await ws.receive_json()
        assert not response["success"]
        assert response["error"]["code"] == "unauthorized"


async def test_subscription_reports_the_new_revision(hass: HomeAssistant, hass_ws_client) -> None:
    await setup(hass)
    ws = await hass_ws_client(hass)
    await ws.send_json_auto_id({"type": f"{DOMAIN}/subscribe"})
    assert (await ws.receive_json())["success"]

    await ws.send_json_auto_id({"type": f"{DOMAIN}/admin/save", "revision": 0, "data": {"releases": []}})
    messages = [await ws.receive_json(), await ws.receive_json()]
    events = [m for m in messages if m["type"] == "event"]
    assert events and events[0]["event"] == {"updated": True, "revision": 1}
