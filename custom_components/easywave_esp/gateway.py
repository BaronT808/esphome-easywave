"""Talks to the ESPHome easywave gateway: send via an ESPHome action, receive via events.

Copyright (C) 2026 BaronT808 - GPL-3.0
"""

from __future__ import annotations

import logging
import secrets

from homeassistant.config_entries import ConfigSubentry
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.dispatcher import async_dispatcher_send

from .const import BUTTONS, CONF_BUTTONS, DOMAIN, ESPHOME_EVENT, SIGNAL_RECEIVED

_LOGGER = logging.getLogger(__name__)


def normalize_button(button: str) -> str | None:
    """Return the button as the ESP writes it (A, b, c, D), or None."""
    for b in BUTTONS:
        if button.lower() == b.lower():
            return b
    return None


def with_pair(buttons: list[str], button: str) -> list[str]:
    """Add a button and its partner (A with B, C with D), in A-B-C-D order."""
    i = BUTTONS.index(button)
    wanted = set(buttons) | {button, BUTTONS[i ^ 1]}
    return [b for b in BUTTONS if b in wanted]


def transmitter_buttons(subentry: ConfigSubentry) -> list[str]:
    """Buttons of a learned transmitter (older entries: A and B)."""
    return list(subentry.data.get(CONF_BUTTONS) or ["A", "b"])


def new_address(used: set[int]) -> int:
    """Pick a random 22-bit transmitter address that is not in use yet."""
    while True:
        address = secrets.randbits(22)
        # avoid all-zero / all-one patterns, they look like noise
        if address not in used and 0xFF < address < 0x3FFF00:
            return address


class EasywaveGateway:
    """One ESP running the easywave ESPHome component."""

    def __init__(self, hass: HomeAssistant, send_service: str) -> None:
        """Initialize."""
        self.hass = hass
        self.send_service = send_service
        self._unsub = None

    @callback
    def async_start(self) -> None:
        """Start listening to received telegrams."""
        self._unsub = self.hass.bus.async_listen(ESPHOME_EVENT, self._handle_event)

    @callback
    def async_stop(self) -> None:
        """Stop listening."""
        if self._unsub:
            self._unsub()
            self._unsub = None

    @callback
    def _handle_event(self, event: Event) -> None:
        address = str(event.data.get("address", "")).lower()
        button = normalize_button(str(event.data.get("button", "")))
        if len(address) != 6 or button is None:
            return
        _LOGGER.debug("Received %s %s", address, button)
        async_dispatcher_send(self.hass, SIGNAL_RECEIVED.format(address), button)

    @property
    def available(self) -> bool:
        """True if the ESPHome action is registered (ESP connected to HA)."""
        return self.hass.services.has_service("esphome", self.send_service)

    async def async_send(self, address: int, button: str, repeats: int = 0) -> None:
        """Send one telegram (button press) with the given address."""
        if not self.available:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="gateway_unavailable",
                translation_placeholders={"service": f"esphome.{self.send_service}"},
            )
        _LOGGER.debug("Send %06x %s (repeats %s)", address, button, repeats)
        await self.hass.services.async_call(
            "esphome",
            self.send_service,
            {"address": address, "key": button, "repeats": repeats},
            blocking=True,
        )
