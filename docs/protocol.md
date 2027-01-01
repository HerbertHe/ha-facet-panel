# FACET catalog protocol

Companion: [FACET Panel firmware](https://github.com/HerbertHe/facet-panel). This is the initial v2 contract; the synthetic fixture in [tests/protocol-v2.json](../tests/protocol-v2.json) contains no actual device data or control code.

HA's ESPHome integration registers actions using the actual ESPHome node name with hyphens converted to underscores (e.g. `esphome.example_panel_catalog_begin_v2`). The configured ESPHome entry, not its human-facing label or IP, defines the target.

1. Panel requests a catalog with event `esphome.facet_catalog_request`: `panel` = actual ESPHome node name; `protocol` = string `"2"`; HA supplies `device_id`. Manager validates entry and native main device identity.
2. Manager sends `panel_context(payload:string)` independently, compatible with existing weather/warnings/mesh fields. The keys `weather_id`, `outside`, `condition` are always present; only QWeather Pro supplies weather. Absent sources produce an empty ID/condition or a null numeric value. `inside` (°C), `humidity` (%) and `co2` (ppm) are always present, numeric or null; null is authoritative and must not be replaced by an unrelated local sensor. Xiaomi BLE Mesh status is detected automatically.
3. `catalog_begin_v2(token:string,chunks:int)`: new unique token; chunks may be 0.
4. `catalog_chunk_v2(token:string,index:int,payload:string)`: send strictly ordered indices 0 through chunks−1. Payload is JSON room object `{"id":"example","name":"Example","devices":[...]}`. Each device includes ID, display name, kind, HA state, features, favorite and compatible domain attributes. Room IDs can repeat across chunks; entity IDs must be globally unique.
5. `catalog_finish_v2(token:string)`: firmware commits only if all chunks are validated and complete. A rejected or interrupted snapshot leaves the previous complete catalog intact.

Bounds: 256 chunks, 128 areas, 180 devices per area, 1024 devices total, 8192 UTF-8 bytes per chunk/context. Manager batches up to 6 rows, further reducing batches as needed. A single over-limit row or over-capacity catalog returns a configuration error; no silent clipping. A failed transport invalidates the fingerprint and is retried with a new token. ESPHome action delivery does not provide semantic commit acknowledgment; an explicit resync sends a fresh full snapshot.

Legacy fallback uses `catalog_begin`, `catalog_chunk`, `catalog_finish` with the same token/room payload without count/index. Only catalog and legacy notice display are compatible; there is no v2 atomicity guarantee. Do not enable the old YAML producer simultaneously.

## Notification contract

- `show_notice_v2(message:string)`: 1–500 Unicode characters, max 2000 UTF-8 bytes. Firmware retains the last 20 messages in RAM, does not automatically open a notification screen.
- `esphome.facet_notice_read`: `panel`, `message` exact original string, HA `device_id`, optional `request_id` (1–64 ASCII letters, digits, hyphens or underscores, unique per tap and boot). Manager checks configured panel, exact delivered notice, recent history (20 messages, up to one hour), rate limit (5 seconds) and explicit TTS plus same-device media player selection before `tts.speak`. `panel_context.notice_tts` is a boolean readiness indicator. If the sender provides a valid request ID and the panel provides `notice_read_result(request_id:string,success:bool)`, Manager returns a correlated acceptance/failure after the service call. A positive acknowledgement means HA accepted the service only, not that audio was audible; malformed/untrusted requests receive no response. Legacy sender without request_id still works without acknowledgement.
- No control actions on catalog sync; no automatic audio; no external token. Only explicit admin API calls or authorized HA automation send notices. This protocol assumes existing trusted HA/ESPHome pairing.

## Verified upstream APIs

Reviewed against HA Core [2026.12.2](https://github.com/home-assistant/core/tree/2026.12.2): [ESPHome service naming and event source](https://github.com/home-assistant/core/blob/2026.12.2/homeassistant/components/esphome/manager.py), [custom panel registration](https://github.com/home-assistant/core/blob/2026.12.2/homeassistant/components/panel_custom/__init__.py), [entity registry](https://github.com/home-assistant/core/blob/2026.12.2/homeassistant/helpers/entity_registry.py), [device registry](https://github.com/home-assistant/core/blob/2026.12.2/homeassistant/helpers/device_registry.py), [label registry](https://github.com/home-assistant/core/blob/2026.12.2/homeassistant/helpers/label_registry.py). Source review and mock tests are not a live HA acceptance test.
