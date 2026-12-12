"""Cover for receivers in operating mode UP/DOWN or UP/STOP/DOWN.

Copyright (C) 2026 BaronT808 - GPL-3.0
"""

from __future__ import annotations

from typing import Any

from homeassistant.components.cover import CoverEntity, CoverEntityFeature
from homeassistant.const import STATE_CLOSED, STATE_OPEN
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from . import EasywaveConfigEntry
from .const import MODE_UP_DOWN, MODE_UP_STOP_DOWN, SUBENTRY_RECEIVER
from .entity import EasywaveEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: EasywaveConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add one cover per UP/DOWN receiver."""
    for subentry in entry.subentries.values():
        if subentry.subentry_type != SUBENTRY_RECEIVER:
            continue
        if subentry.data.get("mode") in (MODE_UP_DOWN, MODE_UP_STOP_DOWN):
            async_add_entities(
                [EasywaveCover(entry.runtime_data, subentry, "cover")],
                config_subentry_id=subentry.subentry_id,
            )


class EasywaveCover(EasywaveEntity, CoverEntity, RestoreEntity):
    """A = open, b = close, c = stop (same as the ESPHome cover and Eldat)."""

    _attr_name = None
    _attr_assumed_state = True
    _attr_is_closed: bool | None = None

    def __init__(self, *args: Any) -> None:
        """Initialize."""
        super().__init__(*args)
        features = CoverEntityFeature.OPEN | CoverEntityFeature.CLOSE
        if self.mode == MODE_UP_STOP_DOWN:
            features |= CoverEntityFeature.STOP
        self._attr_supported_features = features

    async def async_added_to_hass(self) -> None:
        """Restore the last state and follow a hand transmitter."""
        await super().async_added_to_hass()
        if (last := await self.async_get_last_state()) is not None:
            if last.state in (STATE_OPEN, STATE_CLOSED):
                self._attr_is_closed = last.state == STATE_CLOSED
        self.listen_to(self.follow_address)

    async def async_open_cover(self, **kwargs: Any) -> None:
        """Send A."""
        await self.gateway.async_send(self.address, "A")
        self._attr_is_closed = False
        self.async_write_ha_state()

    async def async_close_cover(self, **kwargs: Any) -> None:
        """Send b."""
        await self.gateway.async_send(self.address, "b")
        self._attr_is_closed = True
        self.async_write_ha_state()

    async def async_stop_cover(self, **kwargs: Any) -> None:
        """Send c."""
        await self.gateway.async_send(self.address, "c")

    @callback
    def on_received(self, button: str) -> None:
        """Hand transmitter pressed."""
        if button in ("A", "b"):
            self._attr_is_closed = button == "b"
            self.async_write_ha_state()
