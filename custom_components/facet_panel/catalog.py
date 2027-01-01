"""Pure catalog, curation and context data model.

No HA internals or service execution in this module. All data is scoped to one
panel. Data from the registry determines eligibility before user preferences.
"""
from dataclasses import dataclass, field
import json
import math
import re
from typing import Any

from .const import (
    MAX_AREA_ENTITIES, MAX_AREAS, MAX_CHUNKS, MAX_ENTITIES, MAX_PAYLOAD_BYTES,
    SUPPORTED_DOMAINS,
)

UNASSIGNED = "__unassigned__"
SENSITIVE = re.compile(
    r"unlock|(?:^|[_\W])lock(?:$|[_\W])|garage|restart|reset|reboot|"
    r"factory|firmware|update|pairing|enroll|valve|flush|bidet|"
    r"开锁|解锁|锁车|门锁|车库|重启|复位|恢复出厂|固件|配对|冲水|喷杆|清洗|阀门",
    re.IGNORECASE,
)
TECHNICAL_AREAS = re.compile(
    r"^(?:基础架构(?:层)?|基础设施|网络设备|技术区|技术设备|infrastructure|"
    r"technical|network infrastructure|system devices)$",
    re.IGNORECASE,
)
VALID_ENTITY = re.compile(r"^[a-z0-9_]+\.[a-z0-9_]+$")
VALID_ID = re.compile(r"^[a-zA-Z0-9_-]{1,128}$")


@dataclass
class Row:
    entity_id: str
    name: str
    state: str = "unknown"
    attrs: dict[str, Any] = field(default_factory=dict)
    area_id: str = UNASSIGNED
    device_id: str = ""
    device_name: str = ""
    integration: str = ""
    category: str = ""
    disabled: bool = False
    hidden: bool = False
    labels: frozenset[str] = frozenset()

    @property
    def domain(self) -> str:
        return self.entity_id.split(".", 1)[0]


def text(value: Any, limit: int = 120) -> str:
    """Bound plain-text data; never serialize objects or controls as labels."""
    if not isinstance(value, str):
        return ""
    return "".join(c for c in value if c >= " " or c in "\n\t")[:limit]


def number(value: Any) -> float | int | None:
    return value if (
        not isinstance(value, bool) and isinstance(value, (float, int))
        and abs(value) <= 1e12 and math.isfinite(value)
    ) else None


def pack(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def eligible(row: Row, panel_device_ids: set[str]) -> tuple[bool, str]:
    """Exclude special/diagnostic and sensitive entities, even if explicitly selected."""
    if not VALID_ENTITY.fullmatch(row.entity_id):
        return False, "invalid"
    if row.device_id and row.device_id in panel_device_ids:
        return False, "panel_device"
    if row.disabled or row.hidden or row.category:
        return False, "diagnostic_or_hidden"
    if row.domain not in SUPPORTED_DOMAINS and not (
        row.domain == "button" and row.integration == "hair"
    ):
        return False, "unsupported"
    if "facet_hide" in row.labels:
        return False, "label_hidden"
    if SENSITIVE.search(f"{row.entity_id} {row.name} {row.device_name}"):
        return False, "sensitive"
    return True, ""


def row_data(row: Row, prefs: dict[str, Any]) -> dict[str, Any]:
    a = row.attrs
    brightness = number(a.get("brightness"))
    features = number(a.get("supported_features"))
    modes = a.get("hvac_modes")
    fans = a.get("fan_modes")
    return {
        "id": row.entity_id, "name": prefs.get("alias") or text(row.name) or row.entity_id,
        "state": text(row.state, 64), "kind": row.domain,
        "features": min(0xFFFFFFFF, max(0, int(features or 0))),
        "position": number(a.get("current_position")),
        "tilt": number(a.get("current_tilt_position")),
        "temperature": number(a.get("temperature")),
        "min": number(a.get("min_temp")), "max": number(a.get("max_temp")),
        "step": number(a.get("target_temp_step")),
        "brightness": None if brightness is None else round(min(255, max(0, brightness)) * 100 / 255),
        "percentage": number(a.get("percentage")), "volume": number(a.get("volume_level")),
        "fan_mode": text(a.get("fan_mode"), 64),
        "modes": [text(v, 64) for v in modes[:16] if isinstance(v, str)] if isinstance(modes, list) else [],
        "fans": [text(v, 64) for v in fans[:16] if isinstance(v, str)] if isinstance(fans, list) else [],
        "favorite": prefs.get("favorite", False),
    }


def default_settings() -> dict[str, Any]:
    return {"entities": {}, "rooms": {}, "weather": "", "temperature": "",
            "warning": "", "mesh": "", "indoor_temperature": "", "indoor_humidity": "", "indoor_co2": "",
            "tts": "", "player": "", "tts_language": ""}


def context_eligible(row: Row, key: str, panel_device_ids: set[str] | None = None) -> bool:
    """Validate only indoor sensors and approved automatic outdoor sources."""
    if row.disabled:
        return False
    qweather = row.integration == "qweather_pro"
    if key == "weather":
        return qweather and row.domain == "weather"
    if key == "temperature":
        return qweather and row.domain == "sensor" and (
            number(row.attrs.get("max_temp")) is not None
            or number(row.attrs.get("min_temp")) is not None
            or "real_time_temperature" in row.entity_id
        )
    if key == "warning":
        return qweather and row.domain == "sensor" and "weather_warnings" in row.entity_id
    if key == "mesh":
        return row.integration == "esphome_xiaomi_mesh" and row.domain in ("sensor", "binary_sensor", "switch") and (
            "active_gatt_proxy" in row.entity_id
            or ("mesh_device_count" in row.attrs and "gatt_sessions_count" in row.attrs)
        )
    indoor = {"indoor_temperature": ("temperature", {"°C", "°F", "K"}),
              "indoor_humidity": ("humidity", {"%"}),
              "indoor_co2": ("carbon_dioxide", {"ppm"})}
    if key in indoor:
        device_class, units = indoor[key]
        return (row.domain == "sensor" and not qweather and row.attrs.get("device_class") == device_class
                and row.attrs.get("unit_of_measurement") in units)
    if key == "tts":
        return row.domain == "tts"
    if key == "player":
        return row.domain == "media_player" and row.device_id in (panel_device_ids or set())
    return False


def select_context_sources(rows: list[Row], settings: dict[str, Any], location_name: str = "") -> dict[str, Row | None]:
    """Exclusively auto-select QWeather Pro and the matching associated location."""
    by_id = {r.entity_id: r for r in rows}
    def choose(key, predicate=lambda r: True, preferred=None):
        candidates = sorted((r for r in rows if context_eligible(r, key) and predicate(r)),
                            key=lambda r: (r.state == "unavailable", r.entity_id))
        if preferred:
            best = next((r for r in candidates if preferred(r)), None)
            if best is not None:
                return best
        return candidates[0] if candidates else None
    location = location_name.strip().casefold()
    weather = choose("weather", preferred=lambda r: bool(location and
        text(r.attrs.get("city")).strip().casefold() == location))
    stem = weather.entity_id.split(".", 1)[1].removesuffix("_weather") if weather else ""
    def same_weather(row):
        return bool(weather and ((weather.device_id and row.device_id == weather.device_id)
                                 or (stem and stem in row.entity_id)))
    result = {"weather": weather, "temperature": choose("temperature", same_weather),
              "warning": choose("warning", same_weather), "mesh": choose("mesh")}
    for key in ("indoor_temperature", "indoor_humidity", "indoor_co2"):
        row = by_id.get(settings.get(key))
        result[key] = row if row and context_eligible(row, key) else None
    return result


def indoor_value(row: Row | None, key: str) -> float | None:
    """Return current indoor measurement in Celsius, percent or ppm."""
    if row is None or row.state in ("unknown", "unavailable", ""):
        return None
    try:
        value = number(float(row.state))
    except (TypeError, ValueError, OverflowError):
        return None
    if value is None:
        return None
    unit = row.attrs.get("unit_of_measurement")
    if key == "indoor_temperature":
        if unit == "°F":
            value = (value - 32) * 5 / 9
        elif unit == "K":
            value -= 273.15
    elif key == "indoor_humidity" and not 0 <= value <= 100:
        return None
    elif key == "indoor_co2" and value < 0:
        return None
    return round(value, 2)


def validate_settings(value: dict, rows: list[Row], area_names: dict[str, str],
                      panel_device_ids: set[str]) -> dict[str, Any]:
    """Validate an entire replacement settings document, never blindly merge it."""
    if not isinstance(value, dict) or set(value) - set(default_settings()):
        raise ValueError("Invalid settings fields")
    result = default_settings()
    by_id = {r.entity_id: r for r in rows}
    entities = value.get("entities", {})
    if not isinstance(entities, dict) or len(entities) > MAX_ENTITIES:
        raise ValueError("Invalid entity settings")
    for entity_id, prefs in entities.items():
        if entity_id not in by_id or not isinstance(prefs, dict):
            raise ValueError("Unknown entity")
        if set(prefs) - {"show", "favorite", "alias", "order", "room"}:
            raise ValueError("Invalid entity preference")
        p = {}
        for key in ("show", "favorite"):
            if key in prefs:
                if not isinstance(prefs[key], bool):
                    raise ValueError("Invalid boolean")
                if prefs[key] and not eligible(by_id[entity_id], panel_device_ids)[0]:
                    raise ValueError("Entity is not eligible")
                p[key] = prefs[key]
        if "alias" in prefs:
            if not isinstance(prefs["alias"], str) or len(prefs["alias"]) > 48:
                raise ValueError("Alias too long")
            p["alias"] = text(prefs["alias"], 48).strip()
        if "order" in prefs:
            if type(prefs["order"]) is not int or not 0 <= prefs["order"] <= 9999:
                raise ValueError("Invalid order")
            p["order"] = prefs["order"]
        if "room" in prefs:
            if not isinstance(prefs["room"], str) or (
                prefs["room"] and prefs["room"] not in area_names and prefs["room"] != UNASSIGNED
            ):
                raise ValueError("Unknown room")
            p["room"] = prefs["room"]
        result["entities"][entity_id] = p
    rooms = value.get("rooms", {})
    if not isinstance(rooms, dict) or len(rooms) > MAX_AREAS:
        raise ValueError("Invalid room settings")
    for key, prefs in rooms.items():
        if key not in area_names and key != UNASSIGNED:
            raise ValueError("Unknown room")
        if not isinstance(prefs, dict) or set(prefs) - {"show", "alias", "order"}:
            raise ValueError("Invalid room preference")
        p = {}
        if "show" in prefs:
            if type(prefs["show"]) is not bool:
                raise ValueError("Invalid visibility")
            p["show"] = prefs["show"]
        if "alias" in prefs:
            if not isinstance(prefs["alias"], str) or len(prefs["alias"]) > 48:
                raise ValueError("Alias too long")
            p["alias"] = text(prefs["alias"], 48).strip()
        if "order" in prefs:
            if type(prefs["order"]) is not int or not 0 <= prefs["order"] <= 9999:
                raise ValueError("Invalid order")
            p["order"] = prefs["order"]
        result["rooms"][key] = p
    # Legacy manual outdoor bindings are accepted but deliberately ignored.
    # A weather context always comes from QWeather Pro, never an arbitrary mapping.
    for key in ("indoor_temperature", "indoor_humidity", "indoor_co2", "tts", "player"):
        entity_id = value.get(key, "")
        if not isinstance(entity_id, str):
            raise ValueError("Invalid context binding")
        if entity_id:
            row = by_id.get(entity_id)
            if row is None or not context_eligible(row, key, panel_device_ids):
                if key == "player":
                    raise ValueError("Voice playback must use a media player on this panel")
                raise ValueError(f"Invalid {key} binding")
        result[key] = entity_id
    language = value.get("tts_language", "")
    if not isinstance(language, str) or (language and not re.fullmatch(r"[A-Za-z]{2,8}(?:[-_][A-Za-z0-9]{1,8}){0,3}", language)):
        raise ValueError("Invalid TTS language code")
    result["tts_language"] = language
    return result


def build_catalog(rows: list[Row], area_names: dict[str, str],
                  settings: dict[str, Any], panel_device_ids: set[str]) -> list[dict]:
    """Keep ordered areas and ordered device rows, not a guessed device name mapping."""
    areas: dict[str, list[tuple[tuple, dict]]] = {}
    entity_prefs = settings.get("entities", {})
    room_prefs = settings.get("rooms", {})
    names = dict(area_names)
    names[UNASSIGNED] = "未分区"
    seen: set[str] = set()
    for row in rows:
        if row.entity_id in seen:
            raise ValueError("Duplicate entity ID in catalog")
        seen.add(row.entity_id)
        ok, _ = eligible(row, panel_device_ids)
        if not ok:
            continue
        p = entity_prefs.get(row.entity_id, {})
        area_id = p.get("room") or row.area_id or UNASSIGNED
        if area_id not in names:
            area_id = UNASSIGNED
        room = room_prefs.get(area_id, {})
        if room.get("show") is False:
            continue
        if p.get("show") is False:
            continue
        # Unassigned controls and technical rooms are opt-in; user can override room
        # visibility explicitly or move an entity to a different physical room.
        if area_id == UNASSIGNED and row.domain != "scene" and p.get("show") is not True and "facet_show" not in row.labels:
            continue
        if TECHNICAL_AREAS.fullmatch(names[area_id].strip()) and room.get("show") is not True:
            continue
        # Remote buttons deliberately opt-in; unidentified codes can operate sensitive gear.
        if row.domain == "button" and p.get("show") is not True and "facet_show" not in row.labels:
            continue
        item = row_data(row, p)
        sort = (p.get("order", 5000), row.device_name.casefold(), item["name"].casefold(), row.entity_id)
        areas.setdefault(area_id, []).append((sort, item))
    # Do not silently truncate an over-limit catalog. The panel should retain its last
    # complete snapshot and the manager should surface a useful configuration error.
    if len(areas) > MAX_AREAS or sum(map(len, areas.values())) > MAX_ENTITIES:
        raise ValueError("Catalog exceeds panel capacity; hide some rooms or entities")
    result = []
    for key in sorted(areas, key=lambda k: (room_prefs.get(k, {}).get("order", 5000), k == UNASSIGNED, names[k].casefold(), k)):
        if len(areas[key]) > MAX_AREA_ENTITIES:
            raise ValueError("Too many entities in one area; hide or regroup entities")
        result.append({"id": key, "name": room_prefs.get(key, {}).get("alias") or names[key],
                       "devices": [x[1] for x in sorted(areas[key], key=lambda x: x[0])]})
    return result


def make_chunks(catalog: list[dict]) -> list[str]:
    """Create deterministic bounded, ordered payloads; no clipping or partial catalog."""
    chunks = []
    for area in catalog:
        devices = area["devices"]
        # Keep compatibility with legacy firmware; no more than 6 rows per chunk.
        for start in range(0, max(1, len(devices)), 6):
            pending = devices[start:start + 6]
            while pending:
                n = len(pending)
                while n and len(pack({**area, "devices": pending[:n]}).encode("utf-8")) > MAX_PAYLOAD_BYTES:
                    n -= 1
                if not n:
                    raise ValueError("One catalog device row exceeds the payload limit")
                chunks.append(pack({**area, "devices": pending[:n]}))
                pending = pending[n:]
            if not devices:
                chunks.append(pack(area))
    if len(chunks) > MAX_CHUNKS:
        raise ValueError("Catalog exceeds chunk limit")
    return chunks


def build_context(rows: list[Row], settings: dict[str, Any], forecast: dict | None = None,
                  sources: dict[str, Row | None] | None = None) -> dict:
    """Compatible context; prefer selected weather entity's real daily forecast."""
    if sources is None:
        sources = select_context_sources(rows, settings)
    weather, temp, warning, mesh = (sources[key] for key in ("weather", "temperature", "warning", "mesh"))
    w = weather.attrs if weather and weather.state not in ("unknown", "unavailable") else {}
    t = temp.attrs if temp and temp.state != "unavailable" else {}
    # Avoid mixing Celsius/Fahrenheit from a supplemental sensor. An explicit
    # missing/unsupported source remains unavailable rather than guessed.
    if w.get("temperature_unit") and t.get("unit_of_measurement") and w["temperature_unit"] != t["unit_of_measurement"]:
        t = {}
    fallback_high, fallback_low = number(t.get("max_temp")), number(t.get("min_temp"))
    selected_forecast = (forecast or {}) if weather and weather.state not in ("unknown", "unavailable") else {}
    high, low = number(selected_forecast.get("high")), number(selected_forecast.get("low"))
    if high is None:
        high = fallback_high
    if low is None:
        low = fallback_low
    a = warning.attrs if warning and warning.state not in ("unknown", "unavailable") else {}
    m = mesh.attrs if mesh and mesh.state not in ("unknown", "unavailable") else {}
    mesh_state = text(mesh.state) if mesh else ""
    if mesh and mesh.domain in ("binary_sensor", "switch"):
        mesh_state = {"on":"connected", "off":"disconnected"}.get(mesh_state, mesh_state)
    return {
        "city": text(w.get("city")), "weather_id": weather.entity_id if weather else "",
        "high": high, "low": low,
        "pressure": number(w.get("pressure")), "out_humidity": number(w.get("humidity")),
        "wind_speed": number(w.get("wind_speed")), "visibility": number(w.get("visibility")),
        "pressure_unit": text(w.get("pressure_unit")) or "hPa",
        "wind_speed_unit": text(w.get("wind_speed_unit")) or "km/h",
        "visibility_unit": text(w.get("visibility_unit")) or "km",
        "condition": text(weather.state) if weather else "",
        "outside": number(w.get("temperature")),
        "inside": indoor_value(sources["indoor_temperature"], "indoor_temperature"),
        "humidity": indoor_value(sources["indoor_humidity"], "indoor_humidity"),
        "co2": indoor_value(sources["indoor_co2"], "indoor_co2"),
        "wstate": text(warning.state) if warning else "",
        "title": text(a.get("title"), 240), "text": text(a.get("text"), 1000),
        "instruction": text(a.get("instruction"), 650), "sender": text(a.get("sender")),
        "issued": text(a.get("issued")), "color": text(a.get("color")), "type": text(a.get("type_name")),
        "mesh_state": mesh_state,
        "mesh_devices": number(m.get("mesh_device_count")), "mesh_sessions": number(m.get("gatt_sessions_count")),
    }
