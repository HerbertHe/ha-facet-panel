# 智控面板 (FACET Manager)

[简体中文](README.zh-CN.md) · [FACET Panel firmware](https://github.com/HerbertHe/facet-panel)

A local Home Assistant custom integration for the FACET Panel firmware (JC3248W535 / JC3248W535C). FACET Panel runs the responsive touchscreen on the ESP32-S3; FACET Manager curates what each panel receives and provides an HA-native administrative sidebar. Both projects are GPL-3.0-only and may be released independently.

![FACET Manager desktop example](docs/manager-desktop.png)

*Illustrative preview rendered by the actual Manager frontend with fictional entities and a simulated HA sidebar. The touchscreen preview is a layout illustration, not a hardware screenshot.*

## What it does

- Select an existing paired ESPHome FACET device using its real config-entry ID. No additional Docker service, external database or HA long-lived access token.
- Organize the catalog using HA's area, device and entity registries; show or hide rooms and controls, set display aliases, override room placement, reorder, and set favorites per panel.
- Hide diagnostic/configuration entities, unsupported domains, sensitive controls, the panel's own entities, and technical areas by default. HAIR buttons are opt-in and grouped by device in the **Manager**; the firmware still displays a flat list within each room.
- Automatically discover QWeather Pro for outdoor weather, warnings and forecasts, and the Xiaomi BLE Mesh active GATT proxy for read-only mesh status. Only indoor temperature, humidity and CO₂ sensor bindings are configurable; unavailable sources remain unknown.
- Debounce state changes, avoid sending identical catalog/context snapshots and keep the firmware's previous complete v2 catalog if any chunk is missing.
- Send text notices from the Manager or HA automation. Voice playback is optional, only on explicit speaker tap with a configured TTS engine and a media player belonging to this panel. No automatic voice or media playback.

## Requirements

| Component | Version |
| --- | --- |
| Home Assistant | 2026.12.2 or later (API compatibility reviewed at this tag) |
| [FACET Panel](https://github.com/HerbertHe/facet-panel) | 0.2.0-beta.1 or later recommended; catalog-only fallback for 0.1.22 |
| ESPHome integration | Existing paired FACET panel, online with native API encrypted |
| HACS | Custom integration installation, or manual installation below |

This is an early 0.1.x development release, not a 1.0 hardware acceptance claim. The included automated tests use an isolated mock HA transport and synthetic browser fixtures. Real HA integration and physical touchscreen acceptance must be completed before calling it production-ready.

## Install

1. Pair the panel in **Settings → Devices & services → ESPHome**, and confirm the real device is online. Enable **Allow the device to perform Home Assistant actions** if you want panel control to work.
2. **Disable/remove the legacy FACET room-sync automation** from the firmware's companion YAML package before enabling FACET Manager. Leave unrelated HA configuration intact. There must be one catalog producer per panel. Manager refuses to sync when it detects the original active automation ID `facet_panel_area_catalog`.
3. In HACS add `HerbertHe/ha-facet-panel` as a custom repository, category **Integration**; download and restart HA. Alternatively copy `custom_components/facet_panel` into the HA config directory's `custom_components` and restart.
4. In **Settings → Devices & services → Add integration**, search for **智控面板** and select the real paired ESPHome panel. Repeat for each panel.
5. Open **智控面板** from the sidebar (administrators only). Configure rooms, entities, aliases, favorites, optional indoor sensors and voice. Use **Preview** before **Save & sync**.

The catalog is configuration/UX, not an independent permission boundary for already paired ESPHome devices. HA's native device action permission still applies. Controls excluded from the catalog cannot be restored by a simple preference; for example, diagnostic and known sensitive controls remain excluded.

## Environmental context

Only QWeather Pro supplies outdoor weather and warnings. Daily high/low use today’s daily forecast (cached up to ten minutes), with a matching QWeather Pro real-time sensor’s high/low as fallback where available. No other weather integration is used when QWeather Pro is missing. Mesh status is detected automatically from the Xiaomi BLE Mesh integration. Legacy manually configured outdoor/mesh sources are ignored. Indoor sensors are optional and must expose the appropriate temperature (°C/°F/K), humidity (%) or carbon dioxide (ppm) device class and unit. Unknown or unavailable values stay missing.

## Notices and task feedback

To notify a panel from an HA automation or script:

```yaml
action: facet_panel.send_notice
data:
  panel: "<FACET Manager config entry ID from the sidebar>"
  message: "Task complete"
```

The text is limited to 500 Unicode characters. New firmware adds it to the bounded notification list and does not interrupt gestures. With an explicitly selected TTS entity and the panel's own media player, tapping its speaker control reads a previously delivered notice. Requests are scoped to the same ESPHome device, limited to the recent 20 delivered messages, and rate limited. Select an optional language (e.g. zh-CN); automatic mode uses Mandarin for Chinese-script Google Translate notices, otherwise the engine default. The panel's correlated response indicates only HA service acceptance, never confirmed physical playback. Voice is usable only with an available engine and a panel-owned media player supporting media announcements. On legacy firmware, notices use the old immediate display; tap-to-read requires v2 firmware.

For Microsoft Edge TTS, use the modern integration with a native `tts.*` entity: after downloading from HACS, add and configure the Edge TTS integration in HA. A new engine can have state `unknown` before its first use; it is selectable and ready when its panel-owned announcement player is available. Reopen the Environment & voice tab to refresh sources without losing unsaved settings. Legacy YAML-only providers are not supported.

HA service acceptance is not evidence of physical execution. Use state-triggered HA automations when an actual observed device result is available. The firmware displays command acceptance, observed completion, unknown timeout or failure separately; infrared and RF commands can only report sent/accepted unless a separate feedback sensor exists.

## Development

```sh
python3 -m unittest discover -s tests -v
python3 -m compileall -q custom_components
node --check custom_components/facet_panel/frontend/panel.js
```

See [wire protocol](docs/protocol.md) for snapshot bounds and the shared synthetic fixture. For browser smoke tests, install Playwright in an isolated development environment, start `python3 -m http.server 18765 --bind 127.0.0.1` here, then run `node tests/browser-smoke.cjs`. Optional `PLAYWRIGHT_MODULE`, `CHROME_PATH`, and `FACET_SCREENSHOT` allow using a preinstalled Chromium/Playwright. No real HA connection is involved.

## License

[GPL-3.0-only](LICENSE).
