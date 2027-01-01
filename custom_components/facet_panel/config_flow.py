"""Choose a real paired ESPHome panel; no hostnames or passwords."""
import probatio

from homeassistant import config_entries
from homeassistant.helpers import selector

from .const import DEVICE_ENTRY, DOMAIN
from .manager import is_facet_entry


class FacetConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        used = {entry.data.get(DEVICE_ENTRY) for entry in self._async_current_entries()}
        candidates = {
            entry.entry_id: entry for entry in self.hass.config_entries.async_entries("esphome")
            if entry.entry_id not in used and is_facet_entry(self.hass, entry)
        }
        if not candidates:
            return self.async_abort(reason="no_panels")
        errors = {}
        if user_input is not None:
            entry_id = user_input.get(DEVICE_ENTRY)
            if entry_id not in candidates:
                errors["base"] = "invalid_panel"
            else:
                await self.async_set_unique_id(entry_id)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(title=candidates[entry_id].title, data={DEVICE_ENTRY: entry_id})
        return self.async_show_form(
            step_id="user",
            data_schema=probatio.Schema({
                probatio.Required(DEVICE_ENTRY): selector.SelectSelector(selector.SelectSelectorConfig(
                    options=[{"value": k, "label": v.title} for k, v in candidates.items()],
                    mode=selector.SelectSelectorMode.DROPDOWN,
                )),
            }),
            errors=errors,
        )
