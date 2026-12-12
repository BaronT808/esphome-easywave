"""Event entity for a learned hand transmitter / wall switch.

Copyright (C) 2026 BaronT808 - GPL-3.0
"""

from __future__ import annotations

from homeassistant.components.event import EventDeviceClass, EventEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import EasywaveConfigEntry
from .const import SUBENTRY_TRANSMITTER
from .entity import EasywaveEntity
from .gateway import transmitter_buttons


async def async_setup_entry(
    hass: HomeAssistant,
    entry: EasywaveConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add one event entity per learned transmitter."""
    for subentry in entry.subentries.values():
        if subentry.subentry_type == SUBENTRY_TRANSMITTER:
            async_add_entities(
                [EasywaveTransmitterEvent(entry.runtime_data, subentry, "event")],
                config_subentry_id=subentry.subentry_id,
            )


class EasywaveTransmitterEvent(EasywaveEntity, EventEntity):
    """Fires press_a .. press_d when a button of the transmitter is pressed."""

    _attr_device_class = EventDeviceClass.BUTTON
    _attr_translation_key = "transmitter"

    def __init__(self, *args) -> None:
        """Only the buttons this transmitter has (more are added when pressed)."""
        super().__init__(*args)
        self._attr_event_types = [f"press_{b.lower()}" for b in transmitter_buttons(self.subentry)]

    async def async_added_to_hass(self) -> None:
        """Listen to our own address."""
        await super().async_added_to_hass()
        self.listen_to(f"{self.address:06x}")

    @property
    def available(self) -> bool:
        """Receiving only depends on events, keep it available."""
        return True

    @callback
    def on_received(self, button: str) -> None:
        """A button was pressed."""
        event_type = f"press_{button.lower()}"
        if event_type not in self._attr_event_types:
            return  # new button: the transmitter is reloaded with it in a moment
        self._trigger_event(event_type)
        self.async_write_ha_state()
