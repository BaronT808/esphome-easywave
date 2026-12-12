"""Easywave ESP Gateway: a teach-in assistant for Easywave receivers in Home Assistant.

Uses the ESPHome easywave component (same repository) as radio. The ESPHome setup keeps
working on its own; this integration only adds devices on top of it.

Copyright (C) 2026 BaronT808 - GPL-3.0
"""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect

from .const import CONF_ADDRESS, CONF_BUTTONS, CONF_SEND_SERVICE, SIGNAL_RECEIVED, SUBENTRY_TRANSMITTER
from .gateway import EasywaveGateway, transmitter_buttons, with_pair

PLATFORMS = [Platform.BUTTON, Platform.COVER, Platform.EVENT, Platform.SWITCH]

type EasywaveConfigEntry = ConfigEntry[EasywaveGateway]


async def async_setup_entry(hass: HomeAssistant, entry: EasywaveConfigEntry) -> bool:
    """Set up the gateway and all taught devices (subentries)."""
    gateway = EasywaveGateway(hass, entry.data[CONF_SEND_SERVICE])
    gateway.async_start()
    entry.runtime_data = gateway
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    for subentry in entry.subentries.values():
        if subentry.subentry_type == SUBENTRY_TRANSMITTER:
            _watch_new_buttons(hass, entry, subentry.subentry_id, subentry.data[CONF_ADDRESS])
    entry.async_on_unload(entry.add_update_listener(_async_reload))
    return True


@callback
def _watch_new_buttons(hass: HomeAssistant, entry: EasywaveConfigEntry, subentry_id: str, address: int) -> None:
    """A transmitter shows only the buttons heard so far; a new one is added when it is pressed."""

    @callback
    def _received(button: str) -> None:
        subentry = entry.subentries.get(subentry_id)
        if subentry is None:
            return
        buttons = transmitter_buttons(subentry)
        if button in buttons:
            return
        hass.config_entries.async_update_subentry(
            entry, subentry, data={**subentry.data, CONF_BUTTONS: with_pair(buttons, button)}
        )

    entry.async_on_unload(async_dispatcher_connect(hass, SIGNAL_RECEIVED.format(f"{address:06x}"), _received))


async def _async_reload(hass: HomeAssistant, entry: EasywaveConfigEntry) -> None:
    """Reload when a device was added or removed."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: EasywaveConfigEntry) -> bool:
    """Unload."""
    entry.runtime_data.async_stop()
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
