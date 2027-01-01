"""Minimal HA import surface for isolated adapter tests, not a HA runtime."""
from pathlib import Path
import sys
import types

PACKAGE = Path(__file__).resolve().parents[1] / "custom_components" / "facet_panel"

def module(name, **attrs):
    m = types.ModuleType(name)
    m.__dict__.update(attrs)
    m.__path__ = []
    sys.modules[name] = m
    return m

def setup():
    if "custom_components.facet_panel" in sys.modules:
        return
    module("custom_components").__path__ = [str(PACKAGE.parent)]
    module("custom_components.facet_panel").__path__ = [str(PACKAGE)]
    module("homeassistant")
    module("homeassistant.components")
    module("homeassistant.components.esphome")
    module("homeassistant.components.esphome.const", CONF_ALLOW_SERVICE_CALLS="allow_service_calls",
           CONF_DEVICE_NAME="device_name", DEFAULT_ALLOW_SERVICE_CALLS=True)
    module("homeassistant.const", EVENT_HOMEASSISTANT_STARTED="homeassistant_started", EVENT_STATE_CHANGED="state_changed")
    module("homeassistant.core", HomeAssistant=object, Event=object, callback=lambda f: f)
    module("homeassistant.exceptions", HomeAssistantError=RuntimeError)
    module("homeassistant.helpers")
    module("homeassistant.helpers.area_registry")
    module("homeassistant.helpers.device_registry")
    module("homeassistant.helpers.entity_registry")
    module("homeassistant.helpers.label_registry")
    module("homeassistant.helpers.event", async_call_later=lambda *x: lambda:None, async_track_time_interval=lambda *x: lambda:None)
