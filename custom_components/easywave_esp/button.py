"""Buttons for receivers in operating mode IMPULSE (A) or UNIVERSAL (A, b, c, D).

Copyright (C) 2026 BaronT808 - GPL-3.0
"""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import EasywaveConfigEntry
from .const import BUTTONS, MODE_IMPULSE, MODE_UNIVERSAL, SUBENTRY_RECEIVER, SUBENTRY_TRANSMITTER
from .entity import EasywaveEntity
from .gateway import transmitter_buttons


async def async_setup_entry(
    hass: HomeAssistant,
    entry: EasywaveConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the buttons."""
    for subentry in entry.subentries.values():
        mode = subentry.data.get("mode")
        if subentry.subentry_type == SUBENTRY_TRANSMITTER:
            # press the hand transmitter's buttons from Home Assistant
            mode = SUBENTRY_TRANSMITTER
            buttons = transmitter_buttons(subentry)
        elif subentry.subentry_type != SUBENTRY_RECEIVER:
            continue
        elif mode == MODE_IMPULSE:
            buttons = ["A"]
        elif mode == MODE_UNIVERSAL:
            buttons = BUTTONS
        else:
            continue
        async_add_entities(
            [EasywaveButton(entry.runtime_data, subentry, b, mode) for b in buttons],
            config_subentry_id=subentry.subentry_id,
        )


class EasywaveButton(EasywaveEntity, ButtonEntity):
    """One button press."""

    def __init__(self, gateway, subentry, button: str, mode: str) -> None:
        """Initialize."""
        super().__init__(gateway, subentry, f"button_{button.lower()}")
        self._button = button
        if mode == MODE_IMPULSE:
            self._attr_translation_key = "impulse"
        else:
            self._attr_translation_key = "universal" if mode == MODE_UNIVERSAL else "transmitter"
            self._attr_translation_placeholders = {"button": button.upper()}

    async def async_press(self) -> None:
        """Send the button."""
        await self.gateway.async_send(self.address, self._button)
