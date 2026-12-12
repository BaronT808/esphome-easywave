"""Easywave ESP Gateway: a teach-in assistant for Easywave receivers in Home Assistant.

Uses the ESPHome easywave component (same repository) as radio. The ESPHome setup keeps
working on its own; this integration only adds devices on top of it.

Copyright (C) 2026 BaronT808 - GPL-3.0
"""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .const import CONF_SEND_SERVICE
from .gateway import EasywaveGateway

PLATFORMS = [Platform.BUTTON, Platform.COVER, Platform.EVENT, Platform.SWITCH]

type EasywaveConfigEntry = ConfigEntry[EasywaveGateway]


async def async_setup_entry(hass: HomeAssistant, entry: EasywaveConfigEntry) -> bool:
    """Set up the gateway and all taught devices (subentries)."""
    gateway = EasywaveGateway(hass, entry.data[CONF_SEND_SERVICE])
    gateway.async_start()
    entry.runtime_data = gateway
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_reload))
    return True


async def _async_reload(hass: HomeAssistant, entry: EasywaveConfigEntry) -> None:
    """Reload when a device was added or removed."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: EasywaveConfigEntry) -> bool:
    """Unload."""
    entry.runtime_data.async_stop()
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
