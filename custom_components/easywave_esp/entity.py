"""Common base for Easywave entities.

Copyright (C) 2026 BaronT808 - GPL-3.0
"""

from __future__ import annotations

from homeassistant.config_entries import ConfigSubentry
from homeassistant.core import callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity import Entity

from .const import CONF_ADDRESS, CONF_AREA, CONF_FOLLOW, CONF_MODE, DOMAIN, SIGNAL_RECEIVED
from .gateway import EasywaveGateway


class EasywaveEntity(Entity):
    """An entity that belongs to one taught Easywave device (one subentry)."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, gateway: EasywaveGateway, subentry: ConfigSubentry, key: str) -> None:
        """Initialize."""
        self.gateway = gateway
        self.subentry = subentry
        self.address: int = subentry.data[CONF_ADDRESS]
        self.mode: str | None = subentry.data.get(CONF_MODE)
        self._attr_unique_id = f"{subentry.subentry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, subentry.subentry_id)},
            name=subentry.title,
            manufacturer="Easywave",
            model=f"{subentry.subentry_type} {self.mode}" if self.mode else subentry.subentry_type,
            serial_number=f"{self.address:06x}",
            suggested_area=subentry.data.get(CONF_AREA),
        )

    @property
    def available(self) -> bool:
        """Available while the ESP is connected."""
        return self.gateway.available

    @property
    def extra_state_attributes(self) -> dict[str, str]:
        """Show the radio address (useful for the ESPHome YAML fallback)."""
        return {"easywave_address": f"{self.address:06x}"}

    def listen_to(self, address: str | None) -> None:
        """Call self.on_received(button) for every button press of this address."""
        if not address:
            return
        self.async_on_remove(
            async_dispatcher_connect(self.hass, SIGNAL_RECEIVED.format(address.lower()), self._received)
        )

    @callback
    def _received(self, button: str) -> None:
        self.on_received(button)

    @callback
    def on_received(self, button: str) -> None:
        """Override in subclasses."""

    @property
    def follow_address(self) -> str | None:
        """Address of a hand transmitter whose presses update this entity's state."""
        return self.subentry.data.get(CONF_FOLLOW) or None
