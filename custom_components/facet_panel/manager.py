"""Per-panel synchronization over registered Home Assistant ESPHome actions."""
import asyncio
from collections import deque
import hashlib
import logging
import re
import time
from datetime import datetime, timedelta, timezone
from uuid import uuid4
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from homeassistant.components.esphome.const import (
    CONF_ALLOW_SERVICE_CALLS,
    CONF_DEVICE_NAME,
    DEFAULT_ALLOW_SERVICE_CALLS,
)
from homeassistant.const import EVENT_HOMEASSISTANT_STARTED, EVENT_STATE_CHANGED
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import area_registry as ar, device_registry as dr, entity_registry as er, label_registry as lr
from homeassistant.helpers.event import async_call_later, async_track_time_interval

from .catalog import (
    UNASSIGNED, Row, build_catalog, build_context, context_eligible, default_settings, eligible,
    make_chunks, number, pack, select_context_sources, text, validate_settings,
)
from .const import (
    DEVICE_ENTRY, LEGACY_ACTIONS, MAX_NOTICE, MAX_PAYLOAD_BYTES,
    NOTICE_READ_EVENT, REQUEST_EVENT, SUPPORTED_DOMAINS, V2_ACTIONS,
)

_LOGGER = logging.getLogger(__name__)


def node_name(entry):
    """Service prefix follows the name saved by the real ESPHome integration."""
    return entry.data.get(CONF_DEVICE_NAME, "") if entry else ""


def services_available(hass, entry, names):
    prefix = node_name(entry).replace("-", "_")
    return bool(prefix) and all(hass.services.has_service("esphome", f"{prefix}_{name}") for name in names)


def is_facet_entry(hass, entry):
    if not entry or entry.domain != "esphome" or not node_name(entry):
        return False
    info = getattr(getattr(entry, "runtime_data", None), "device_info", None)
    project = getattr(info, "project_name", "") or ""
    return project in {"facethome.facet-panel"} or any(
        services_available(hass, entry, names) for names in (V2_ACTIONS, LEGACY_ACTIONS)
    )


def registered_rows(hass: HomeAssistant):
    """Resolve entity->device->area through HA registries; never infer from names."""
    entity_registry = er.async_get(hass)
    devices = dr.async_get(hass)
    area_registry = ar.async_get(hass)
    areas = {area.id: area.name for area in area_registry.areas.values()}
    label_registry = lr.async_get(hass)
    states = {state.entity_id: state for state in hass.states.async_all()}
    registry = entity_registry.entities
    rows = []
    for entity_id in sorted(set(registry) | set(states)):
        entry = registry.get(entity_id)
        state = states.get(entity_id)
        device_id = (entry.device_id or "") if entry else ""
        device = devices.async_get(device_id) if device_id else None
        area_id = ((entry.area_id if entry else None) or (device.area_id if device else None) or UNASSIGNED)
        labels = set(getattr(entry, "labels", ()) or ()) | set(getattr(device, "labels", ()) or ())
        area = area_registry.async_get_area(area_id) if area_id != UNASSIGNED else None
        labels.update(getattr(area, "labels", ()) or ())
        labels.update(
            label.name.casefold() for label_id in list(labels)
            if (label := label_registry.async_get_label(label_id)) is not None
        )
        attrs = dict(state.attributes) if state else {}
        if entry is not None:
            device_class = getattr(entry, "device_class", None) or getattr(entry, "original_device_class", None)
            unit = getattr(entry, "unit_of_measurement", None)
            if device_class:
                attrs.setdefault("device_class", device_class)
            if unit:
                attrs.setdefault("unit_of_measurement", unit)
        rows.append(Row(
            entity_id=entity_id,
            name=(entry.name if entry else None) or attrs.get("friendly_name") or (entry.original_name if entry else None) or entity_id,
            state=state.state if state else "unavailable",
            attrs=attrs, area_id=area_id, device_id=device_id,
            device_name=((device.name_by_user or device.name or "") if device else ""),
            integration=(entry.platform if entry else ""),
            category=str(entry.entity_category or "") if entry else "",
            disabled=bool(entry and entry.disabled_by), hidden=bool(entry and entry.hidden_by),
            labels=frozenset(labels),
        ))
    return rows, areas


class PanelManager:
    """Own one config entry, its preferences and serialized catalog stream."""
    def __init__(self, hass, entry):
        self.hass = hass
        self.entry = entry
        self.lock = asyncio.Lock()
        self.cancel_delay = None
        self.unsubscribers = []
        self.task = None
        self.force = False
        self.reschedule = False
        self.stopped = False
        self.digest = None
        self.context_digest = None
        self.last_sync = 0
        self.last_error = ""
        self.protocol = 0
        self.catalog_count = 0
        self.forecast_key = None
        self.forecast_checked = 0.0
        self.forecast_values = {}
        self.notices = deque(maxlen=20)
        self.read_requests = deque(maxlen=64)
        self.last_read = 0.0
        self.reading = False

    @property
    def esphome_entry(self):
        return self.hass.config_entries.async_get_entry(self.entry.data[DEVICE_ENTRY])

    @property
    def name(self):
        return node_name(self.esphome_entry)

    @property
    def settings(self):
        return {**default_settings(), **self.entry.options}

    def device_ids(self):
        device_registry = dr.async_get(self.hass)
        entry_id = self.entry.data[DEVICE_ENTRY]
        return {device.id for device in (*dr.async_entries_for_config_entry(device_registry, entry_id),
            *dr.async_child_entries_for_config_entry(device_registry, entry_id))}

    def permission(self):
        entry = self.esphome_entry
        return bool(entry and entry.options.get(CONF_ALLOW_SERVICE_CALLS, DEFAULT_ALLOW_SERVICE_CALLS))

    def current_protocol(self):
        if services_available(self.hass, self.esphome_entry, V2_ACTIONS):
            return 2
        if services_available(self.hass, self.esphome_entry, LEGACY_ACTIONS):
            return 1
        return 0

    def notice_tts_ready(self, rows=None, device_ids=None):
        """Report configured, available provider and panel-owned announcement player."""
        if rows is None:
            rows, _ = registered_rows(self.hass)
        if device_ids is None:
            device_ids = self.device_ids()
        s = self.settings
        if not s.get("tts") or not s.get("player") or not self.permission():
            return False
        if not self.hass.services.has_service("tts", "speak"):
            return False
        by_id = {row.entity_id: row for row in rows}
        tts, player = by_id.get(s["tts"]), by_id.get(s["player"])
        if not tts or not player or tts.disabled or player.disabled:
            return False
        # HA TextToSpeechEntity state is its last-spoken timestamp, or
        # "unknown" before first use; the latter is valid (e.g. new Edge TTS).
        if not context_eligible(tts, "tts") or tts.state in ("unavailable", ""):
            return False
        if (player.domain != "media_player" or player.device_id not in device_ids
                or player.state in ("unavailable", "unknown", "")):
            return False
        # HA 2026.12 MediaPlayerEntityFeature.PLAY_MEDIA=512 and MEDIA_ANNOUNCE=1048576.
        # Do not use a non-announcement player that could disrupt media playback.
        features = player.attrs.get("supported_features", 0)
        return isinstance(features, int) and features & 1049088 == 1049088

    def same_panel(self, event: Event):
        # HA includes device_id for native ESPHome events. The user-supplied name
        # disambiguates protocol v2; older firmware emits no name.
        main_id = getattr(getattr(self.esphome_entry, "runtime_data", None), "main_device_entry_id", None)
        return bool(
            event.data.get("device_id") in ({main_id} if main_id else self.device_ids())
            and (not event.data.get("panel") or event.data.get("panel") == self.name)
        )

    async def call(self, service, data):
        name = self.name.replace("-", "_")
        if not name or not self.hass.services.has_service("esphome", f"{name}_{service}"):
            raise HomeAssistantError("Panel action is unavailable")
        await self.hass.services.async_call("esphome", f"{name}_{service}", data, blocking=True)

    @callback
    def schedule(self, force=False):
        if self.stopped:
            return
        self.force |= force
        if self.task is not None:
            self.reschedule = True
        if self.cancel_delay is None and self.task is None:
            self.cancel_delay = async_call_later(self.hass, 1.0, self._launch)

    @callback
    def _launch(self, _now=None):
        self.cancel_delay = None
        if not self.stopped and self.task is None:
            self.task = self.entry.async_create_background_task(self.hass, self._run(), "facet_catalog_sync", eager_start=False)

    async def _run(self):
        force, self.force = self.force, False
        self.reschedule = False
        try:
            await self.sync(force=force)
        except (HomeAssistantError, ValueError, TimeoutError) as exc:
            self.last_error = str(exc)
            # Invalidate both fingerprints so the next retry sends a complete
            # snapshot instead of treating partially delivered data as current.
            self.digest = self.context_digest = None
            _LOGGER.debug("FACET sync failed for %s: %s", self.name, exc)
        finally:
            self.task = None
            if (self.force or self.reschedule) and not self.stopped:
                self.reschedule = False
                self.schedule()

    def legacy_conflict(self):
        """Do not let the old YAML producer race the new manager."""
        for e in er.async_get(self.hass).entities.values():
            if e.domain == "automation" and e.unique_id == "facet_panel_area_catalog":
                state = self.hass.states.get(e.entity_id)
                if state and state.state == "on":
                    return True
        return False

    def forecast_day(self):
        """HA local calendar date; don't mistake tomorrow's forecast for today."""
        try:
            zone = ZoneInfo(getattr(getattr(self.hass, "config", None), "time_zone", "UTC") or "UTC")
        except (ZoneInfoNotFoundError, ValueError):
            zone = timezone.utc
        return datetime.now(zone).date(), zone

    async def daily_forecast(self, weather: Row | None) -> dict:
        """Fetch a selected weather entity's daily forecast at most every 10 minutes."""
        if weather is None or weather.state in ("unknown", "unavailable", ""):
            return {}
        features = weather.attrs.get("supported_features", 0)
        if not isinstance(features, int) or not features & 1:
            return {}
        if not self.hass.services.has_service("weather", "get_forecasts"):
            return {}
        today, zone = self.forecast_day()
        key = (weather.entity_id, today)
        now = time.monotonic()
        if self.forecast_key == key and now - self.forecast_checked < 600:
            return self.forecast_values
        self.forecast_key = key
        self.forecast_checked = now
        self.forecast_values = {}
        try:
            async with asyncio.timeout(3):
                result = await self.hass.services.async_call(
                    "weather", "get_forecasts",
                    {"entity_id": weather.entity_id, "type": "daily"},
                    blocking=True, return_response=True,
                )
        except (HomeAssistantError, TimeoutError):
            # An unavailable forecast must not be invented; context falls back to
            # a verified supplemental max/min source for this selected weather.
            return {}
        if not isinstance(result, dict) or not isinstance(result.get(weather.entity_id), dict):
            return {}
        forecasts = result[weather.entity_id].get("forecast", [])
        if not isinstance(forecasts, list):
            return {}
        for item in forecasts:
            if not isinstance(item, dict) or not isinstance(item.get("datetime"), str):
                continue
            try:
                point = datetime.fromisoformat(item["datetime"].replace("Z", "+00:00"))
            except ValueError:
                continue
            day = point.astimezone(zone).date() if point.tzinfo is not None else point.date()
            if day != today:
                continue
            self.forecast_values = {"high": number(item.get("temperature")),
                                    "low": number(item.get("templow"))}
            break
        return self.forecast_values

    async def sync(self, *, force=False):
        async with self.lock:
            protocol = self.current_protocol()
            self.protocol = protocol
            if self.legacy_conflict():
                self.last_error = "Disable the FACET legacy YAML room-sync automation before using Manager"
                self.digest = self.context_digest = None
                return
            if not protocol:
                self.last_error = "Panel unavailable or not running FACET firmware"
                self.digest = self.context_digest = None
                return
            rows, areas = registered_rows(self.hass)
            settings = self.settings
            device_ids = self.device_ids()
            catalog = build_catalog(rows, areas, settings, device_ids)
            chunks = make_chunks(catalog)
            location = getattr(getattr(self.hass, "config", None), "location_name", "") or ""
            sources = select_context_sources(rows, settings, location)
            forecast = await self.daily_forecast(sources["weather"])
            context_data = build_context(rows, settings, forecast, sources)
            context_data["notice_tts"] = self.notice_tts_ready(rows, device_ids)
            context = pack(context_data)
            if len(context.encode("utf-8")) > MAX_PAYLOAD_BYTES:
                raise ValueError("Weather context exceeds panel payload limit")
            catalog_digest = hashlib.sha256(pack(catalog).encode()).digest()
            context_digest = hashlib.sha256(context.encode()).digest()
            if force or self.context_digest != context_digest:
                await self.call("panel_context", {"payload": context})
                self.context_digest = context_digest
            if force or self.digest != catalog_digest:
                token = uuid4().hex
                suffix = "_v2" if protocol == 2 else ""
                begin = {"token": token}
                if protocol == 2:
                    begin["chunks"] = len(chunks)
                await self.call("catalog_begin" + suffix, begin)
                for index, chunk in enumerate(chunks):
                    data = {"token": token, "payload": chunk}
                    if protocol == 2:
                        data["index"] = index
                    await self.call("catalog_chunk" + suffix, data)
                await self.call("catalog_finish" + suffix, {"token": token})
                self.digest = catalog_digest
                self.catalog_count = sum(len(a["devices"]) for a in catalog)
            self.last_sync = time.time()
            self.last_error = ""

    @callback
    def _state_change(self, event):
        entity_id = event.data.get("entity_id", "")
        domain = entity_id.split(".", 1)[0]
        bindings = self.settings
        if (domain in SUPPORTED_DOMAINS or domain in ("weather", "button", "automation", "tts")
                or entity_id in (bindings["indoor_temperature"], bindings["indoor_humidity"], bindings["indoor_co2"], bindings["tts"], bindings["player"])
                or (domain in ("sensor", "binary_sensor") and ("qweather_pro" in entity_id or "active_gatt_proxy" in entity_id))):
            self.schedule()

    @callback
    def _request(self, event):
        if self.same_panel(event):
            self.schedule(force=True)

    @callback
    def _service_changed(self, event):
        if event.data.get("domain") == "esphome" and event.data.get("service", "").startswith(self.name.replace("-", "_") + "_"):
            self.schedule(force=True)
        elif event.data.get("domain") == "tts" and event.data.get("service") == "speak":
            self.schedule()

    @callback
    def _registry_changed(self, _event):
        self.schedule()

    @callback
    def _tick(self, _when):
        self.schedule()

    @callback
    def start(self):
        self.unsubscribers = [
            self.hass.bus.async_listen(EVENT_HOMEASSISTANT_STARTED, self._registry_changed),
            self.hass.bus.async_listen(EVENT_STATE_CHANGED, self._state_change),
            self.hass.bus.async_listen(REQUEST_EVENT, self._request),
            self.hass.bus.async_listen(NOTICE_READ_EVENT, self._notice_read),
            self.hass.bus.async_listen("service_registered", self._service_changed),
            self.hass.bus.async_listen("service_removed", self._service_changed),
            self.hass.bus.async_listen("entity_registry_updated", self._registry_changed),
            self.hass.bus.async_listen("device_registry_updated", self._registry_changed),
            self.hass.bus.async_listen("area_registry_updated", self._registry_changed),
            self.hass.bus.async_listen("label_registry_updated", self._registry_changed),
            async_track_time_interval(self.hass, self._tick, timedelta(seconds=30)),
        ]
        self.schedule(force=True)

    async def stop(self):
        self.stopped = True
        if self.cancel_delay:
            self.cancel_delay()
            self.cancel_delay = None
        for unsub in self.unsubscribers:
            unsub()
        self.unsubscribers.clear()
        if self.task:
            self.task.cancel()
            try:
                await self.task
            except asyncio.CancelledError:
                pass

    async def send_notice(self, message):
        if not isinstance(message, str) or not message.strip() or len(message) > MAX_NOTICE:
            raise HomeAssistantError(f"Notice must contain 1–{MAX_NOTICE} characters")
        clean = text(message, MAX_NOTICE)
        if clean != message:
            raise HomeAssistantError("Notice contains unsupported control characters")
        service = "show_notice_v2" if services_available(self.hass, self.esphome_entry, ("show_notice_v2",)) else "show_notice"
        await self.call(service, {"message": message})
        self.notices.append((message, time.monotonic()))

    @callback
    def _notice_read(self, event):
        message = event.data.get("message")
        request_id = event.data.get("request_id", "")
        now = time.monotonic()
        if not self.same_panel(event) or event.data.get("panel") != self.name:
            return
        if not isinstance(message, str) or not message or len(message) > MAX_NOTICE:
            return
        # v2 older firmware has no request_id; new firmware uses a short ASCII
        # correlation token. Never acknowledge malformed or undelivered requests.
        if not isinstance(request_id, str) or (request_id and not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", request_id)):
            return
        if not any(message == delivered and now - at <= 3600 for delivered, at in self.notices):
            return
        if request_id:
            if request_id in self.read_requests:
                return
            self.read_requests.append(request_id)
        s = self.settings
        rows, _ = registered_rows(self.hass)
        if now - self.last_read < 5 or self.reading or not self.notice_tts_ready(rows, self.device_ids()):
            if request_id:
                self.entry.async_create_background_task(self.hass, self._notice_ack(request_id, False), "facet_notice_ack")
            return
        self.last_read = now
        self.reading = True
        language = s.get("tts_language", "")
        # Google Translate accepts an explicit language override. In automatic
        # mode Chinese-script notices use zh-CN; other providers retain defaults.
        engine = next((row for row in rows if row.entity_id == s["tts"]), None)
        if not language and engine and engine.integration == "google_translate" and re.search(r"[㐀-鿿]", message):
            language = "zh-CN"
        self.entry.async_create_background_task(
            self.hass, self._speak(s["tts"], s["player"], message, language, request_id), "facet_notice_read"
        )

    async def _notice_ack(self, request_id, success):
        if not request_id or not services_available(self.hass, self.esphome_entry, ("notice_read_result",)):
            return
        try:
            async with asyncio.timeout(3):
                await self.call("notice_read_result", {"request_id": request_id, "success": success})
        except (HomeAssistantError, TimeoutError) as exc:
            _LOGGER.debug("FACET acknowledgement delivery failed: %s", type(exc).__name__)

    async def _speak(self, tts, player, message, language="", request_id=""):
        accepted = False
        try:
            data = {"entity_id": tts, "media_player_entity_id": player,
                    "message": message, "cache": False}
            if language:
                data["language"] = language
            async with asyncio.timeout(8):
                await self.hass.services.async_call("tts", "speak", data, blocking=True)
            accepted = True
        except (HomeAssistantError, TimeoutError) as exc:
            # Avoid logging exception text that could contain the actual notice.
            _LOGGER.warning("FACET notice request was not accepted (%s)", type(exc).__name__)
        finally:
            self.reading = False
            await self._notice_ack(request_id, accepted)

    def describe(self):
        rows, areas = registered_rows(self.hass)
        device_ids = self.device_ids()
        catalog = []
        error = ""
        try:
            catalog = build_catalog(rows, areas, self.settings, device_ids)
        except ValueError as exc:
            error = str(exc)
        visible = {d["id"] for a in catalog for d in a["devices"]}
        candidates = []
        context_options = {"indoor_temperature": [], "indoor_humidity": [], "indoor_co2": [], "tts": [], "player": []}
        for row in rows:
            ok, reason = eligible(row, device_ids)
            if row.domain in SUPPORTED_DOMAINS or row.domain == "button":
                candidates.append({
                    "id": row.entity_id, "name": row.name, "state": row.state,
                    "kind": row.domain, "area": row.area_id, "device": row.device_name,
                    "device_id": row.device_id, "eligible": ok, "excluded": reason,
                    "visible": row.entity_id in visible,
                })
            for key in context_options:
                if context_eligible(row, key, device_ids):
                    context_options[key].append({"id": row.entity_id, "name": row.name, "state": row.state})
        sources = select_context_sources(rows, self.settings, getattr(getattr(self.hass, "config", None), "location_name", "") or "")
        context_sources = {key: {"id": row.entity_id, "name": row.name, "state": row.state}
                           if row else None for key, row in sources.items()}
        return {
            "entry_id": self.entry.entry_id, "name": self.name, "title": self.entry.title,
            "protocol": self.current_protocol(), "allow_actions": self.permission(),
            "last_sync": self.last_sync, "error": error or ("Disable the FACET legacy YAML room-sync automation before using Manager" if self.legacy_conflict() else self.last_error),
            "settings": self.settings, "areas": {**areas, UNASSIGNED: "未分区"},
            "entities": candidates, "context_options": context_options, "context_sources": context_sources, "catalog": catalog,
            "notice_supported": services_available(self.hass, self.esphome_entry, ("show_notice_v2",)),
            "notice_tts_ready": self.notice_tts_ready(rows, device_ids),
        }

    async def save(self, value):
        rows, areas = registered_rows(self.hass)
        cleaned = validate_settings(value, rows, areas, self.device_ids())
        # Validate capacity and wire size before changing persistent settings.
        make_chunks(build_catalog(rows, areas, cleaned, self.device_ids()))
        self.hass.config_entries.async_update_entry(self.entry, options=cleaned)
        self.schedule(force=True)
