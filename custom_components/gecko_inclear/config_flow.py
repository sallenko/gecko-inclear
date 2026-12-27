"""Config flow for Gecko in.clear."""

from typing import Any

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult

from .const import DOMAIN, GECKO_DOMAIN


class InClearConfigFlow(ConfigFlow, domain=DOMAIN):
    """Confirm and add. There is nothing to configure."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the only step."""
        if not self.hass.config_entries.async_entries(GECKO_DOMAIN):
            return self.async_abort(reason="gecko_missing")
        if user_input is not None:
            return self.async_create_entry(title="Gecko in.clear", data={})
        return self.async_show_form(step_id="user")
