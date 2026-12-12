"""Switch for receivers in operating mode ON/OFF or HEATING.

Copyright (C) 2026 BaronT808 - GPL-3.0
"""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import STATE_ON
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.restore_state import RestoreEntity

from . import EasywaveConfigEntry
from .const import HEATING_RESEND_HOURS, MODE_HEATING, MODE_ON_OFF, SUBENTRY_RECEIVER
from .entity import EasywaveEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: EasywaveConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add one switch per ON/OFF or HEATING receiver."""
    for subentry in entry.subentries.values():
        if subentry.subentry_type != SUBENTRY_RECEIVER:
            continue
        if subentry.data.get("mode") in (MODE_ON_OFF, MODE_HEATING):
            async_add_entities(
                [EasywaveSwitch(entry.runtime_data, subentry, "switch")],
                config_subentry_id=subentry.subentry_id,
            )


class EasywaveSwitch(EasywaveEntity, SwitchEntity, RestoreEntity):
    """A = on, b = off. Easywave has no feedback, so the state is the last command."""

    _attr_name = None
    _attr_assumed_state = True

    async def async_added_to_hass(self) -> None:
        """Restore the last state, follow a hand transmitter, start heating resend."""
        await super().async_added_to_hass()
        if (last := await self.async_get_last_state()) is not None:
            self._attr_is_on = last.state == STATE_ON
        self.listen_to(self.follow_address)
        if self.mode == MODE_HEATING:
            self.async_on_remove(
                async_track_time_interval(self.hass, self._resend, timedelta(hours=HEATING_RESEND_HOURS))
            )

    async def _resend(self, _now: Any) -> None:
        """Heating actuators switch off if they hear nothing for a long time."""
        if self._attr_is_on is not None and self.available:
            await self.gateway.async_send(self.address, "A" if self._attr_is_on else "b")

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Send A."""
        await self.gateway.async_send(self.address, "A")
        self._attr_is_on = True
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Send b."""
        await self.gateway.async_send(self.address, "b")
        self._attr_is_on = False
        self.async_write_ha_state()

    @callback
    def on_received(self, button: str) -> None:
        """Hand transmitter pressed: A = on, b = off."""
        if button in ("A", "b"):
            self._attr_is_on = button == "A"
            self.async_write_ha_state()
