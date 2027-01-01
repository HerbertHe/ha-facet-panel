"""FACET Manager HACS integration and admin-only configuration panel."""
from pathlib import Path

import probatio
from homeassistant.components import frontend, panel_custom, websocket_api
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.service import async_register_admin_service

from .catalog import build_catalog, make_chunks, validate_settings
from .const import DOMAIN, MAX_NOTICE, PANEL_PATH, STATIC_PATH, VERSION
from .manager import PanelManager, registered_rows

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config):
    """Register static resources and authenticated administrative commands once."""
    hass.data.setdefault(DOMAIN, {})
    await hass.http.async_register_static_paths([
        StaticPathConfig(STATIC_PATH, str(Path(__file__).parent / "frontend"), False),
    ])
    for handler in (ws_panels, ws_describe, ws_save, ws_preview, ws_sync, ws_notice):
        websocket_api.async_register_command(hass, handler)
    async def send_notice(call):
        await _service_notice(hass, call)

    async_register_admin_service(
        hass, DOMAIN, "send_notice", send_notice,
        schema=probatio.Schema({
            probatio.Required("panel"): str,
            probatio.Required("message"): probatio.All(str, probatio.Length(min=1, max=MAX_NOTICE)),
        }),
    )
    return True


async def async_setup_entry(hass, entry):
    managers = hass.data[DOMAIN]
    if not managers:
        await panel_custom.async_register_panel(
            hass, frontend_url_path=PANEL_PATH, webcomponent_name="facet-manager-panel",
            sidebar_title="智控面板" if (getattr(hass.config, "language", "") or "").startswith("zh") else "FACET Manager", sidebar_icon="mdi:tablet-dashboard",
            module_url=f"{STATIC_PATH}/panel.js?v={VERSION}", require_admin=True,
            config_panel_domain=DOMAIN,
        )
    manager = PanelManager(hass, entry)
    managers[entry.entry_id] = manager
    manager.start()
    return True


async def async_unload_entry(hass, entry):
    managers = hass.data[DOMAIN]
    manager = managers.pop(entry.entry_id)
    await manager.stop()
    if not managers:
        frontend.async_remove_panel(hass, PANEL_PATH)
    return True


def _manager(hass, panel):
    manager = hass.data[DOMAIN].get(panel)
    if manager is None:
        raise ValueError("Unknown panel")
    return manager


async def _service_notice(hass, call: ServiceCall):
    try:
        manager = _manager(hass, call.data["panel"])
        await manager.send_notice(call.data["message"])
    except ValueError as exc:
        raise HomeAssistantError(str(exc)) from exc


@websocket_api.websocket_command({"type": "facet_panel/panels"})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_panels(hass, connection, msg):
    connection.send_result(msg["id"], [
        {"entry_id": k, "title": m.entry.title, "name": m.name, "protocol": m.current_protocol()}
        for k, m in hass.data[DOMAIN].items()
    ])


@websocket_api.websocket_command({
    "type": "facet_panel/describe",
    probatio.Required("panel"): str,
})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_describe(hass, connection, msg):
    try:
        result = _manager(hass, msg["panel"]).describe()
    except ValueError as exc:
        connection.send_error(msg["id"], "invalid_panel", str(exc))
        return
    connection.send_result(msg["id"], result)


@websocket_api.websocket_command({
    "type": "facet_panel/save",
    probatio.Required("panel"): str,
    probatio.Required("settings"): dict,
})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_save(hass, connection, msg):
    try:
        manager = _manager(hass, msg["panel"])
        await manager.save(msg["settings"])
    except (ValueError, HomeAssistantError) as exc:
        connection.send_error(msg["id"], "invalid_settings", str(exc))
        return
    connection.send_result(msg["id"], manager.describe())


@websocket_api.websocket_command({
    "type": "facet_panel/sync",
    probatio.Required("panel"): str,
})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_sync(hass, connection, msg):
    try:
        _manager(hass, msg["panel"]).schedule(force=True)
    except ValueError as exc:
        connection.send_error(msg["id"], "invalid_panel", str(exc))
        return
    connection.send_result(msg["id"], {"queued": True})


@websocket_api.websocket_command({
    "type": "facet_panel/notice",
    probatio.Required("panel"): str,
    probatio.Required("message"): str,
})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_notice(hass, connection, msg):
    try:
        await _manager(hass, msg["panel"]).send_notice(msg["message"])
    except (ValueError, HomeAssistantError) as exc:
        connection.send_error(msg["id"], "notice_failed", str(exc))
        return
    connection.send_result(msg["id"], {"sent": True})

@websocket_api.websocket_command({
    "type": "facet_panel/preview",
    probatio.Required("panel"): str,
    probatio.Required("settings"): dict,
})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_preview(hass, connection, msg):
    try:
        manager = _manager(hass, msg["panel"])
        rows, areas = registered_rows(hass)
        clean = validate_settings(msg["settings"], rows, areas, manager.device_ids())
        catalog = build_catalog(rows, areas, clean, manager.device_ids())
        make_chunks(catalog)
    except ValueError as exc:
        connection.send_error(msg["id"], "invalid_settings", str(exc))
        return
    connection.send_result(msg["id"], catalog)
