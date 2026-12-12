"""Config flow: add the gateway, then teach receivers and learn transmitters step by step.

Copyright (C) 2026 BaronT808 - GPL-3.0
"""

from __future__ import annotations

import asyncio
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    ConfigSubentryFlow,
    SubentryFlowResult,
)
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers.selector import (
    AreaSelector,
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
)
from homeassistant.helpers.service_info.zeroconf import ZeroconfServiceInfo

from .const import (
    CONF_ADDRESS,
    CONF_AREA,
    CONF_BUTTONS,
    CONF_FOLLOW,
    CONF_MODE,
    CONF_SEND_SERVICE,
    DOMAIN,
    ESPHOME_EVENT,
    LEARN_REPEATS,
    MODE_ON_OFF,
    MODES,
    SEND_ACTION_SUFFIX,
    SUBENTRY_RECEIVER,
    SUBENTRY_TRANSMITTER,
    TRANSMITTER_WAIT_SECONDS,
)
from .gateway import EasywaveGateway, new_address, normalize_button, with_pair

CONF_NAME = "name"
CONF_DEVICE = "device"


def send_service_for(node: str) -> str:
    """ESPHome names the action <node name with _>_<action>."""
    return f"{node.replace('-', '_')}_{SEND_ACTION_SUFFIX}"


def _esphome_nodes(hass: HomeAssistant) -> dict[str, str]:
    """All ESPHome devices in HA: node name -> display name."""
    nodes: dict[str, str] = {}
    for entry in hass.config_entries.async_entries("esphome"):
        node = entry.data.get("device_name")
        if node:
            nodes[node] = f"{entry.title} ({node})" if entry.title != node else node
    return nodes


def _used_addresses(entry: ConfigEntry) -> set[int]:
    return {s.data[CONF_ADDRESS] for s in entry.subentries.values() if CONF_ADDRESS in s.data}


def _area_name(hass: HomeAssistant, area_id: str | None) -> str | None:
    if not area_id:
        return None
    area = ar.async_get(hass).async_get_area(area_id)
    return area.name if area else None


class EasywaveConfigFlow(ConfigFlow, domain=DOMAIN):
    """Add an ESP gateway: pick the ESPHome device, or confirm a discovered one."""

    VERSION = 1

    def __init__(self) -> None:
        """Initialize."""
        self._node: str | None = None

    @classmethod
    @callback
    def async_get_supported_subentry_types(cls, config_entry: ConfigEntry) -> dict[str, type[ConfigSubentryFlow]]:
        """Devices that can be added to a gateway."""
        return {
            SUBENTRY_RECEIVER: ReceiverSubentryFlow,
            SUBENTRY_TRANSMITTER: TransmitterSubentryFlow,
        }

    async def _async_create(self, node: str) -> ConfigFlowResult:
        await self.async_set_unique_id(node)
        self._abort_if_unique_id_configured()
        return self.async_create_entry(title=node, data={CONF_SEND_SERVICE: send_service_for(node)})

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Choose the ESPHome device that runs the easywave component."""
        nodes = _esphome_nodes(self.hass)
        if not nodes:
            return self.async_abort(reason="no_esphome")
        errors: dict[str, str] = {}
        if user_input is not None:
            node = user_input[CONF_DEVICE]
            if self.hass.services.has_service("esphome", send_service_for(node)):
                return await self._async_create(node)
            errors["base"] = "no_action"
        with_action = [n for n in nodes if self.hass.services.has_service("esphome", send_service_for(n))]
        default = (with_action or list(nodes))[0]
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_DEVICE, default=default): SelectSelector(
                        SelectSelectorConfig(
                            options=[SelectOptionDict(value=n, label=t) for n, t in nodes.items()],
                            mode=SelectSelectorMode.DROPDOWN,
                        )
                    )
                }
            ),
            errors=errors,
        )

    async def async_step_zeroconf(self, discovery_info: ZeroconfServiceInfo) -> ConfigFlowResult:
        """An ESPHome device called easywave... was found on the network."""
        node = discovery_info.name.split(".")[0]
        await self.async_set_unique_id(node)
        self._abort_if_unique_id_configured()
        self._node = node
        self.context["title_placeholders"] = {"name": node}
        return await self.async_step_discovery_confirm()

    async def async_step_discovery_confirm(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Ask before adding the discovered gateway."""
        assert self._node is not None
        errors: dict[str, str] = {}
        if user_input is not None:
            if self.hass.services.has_service("esphome", send_service_for(self._node)):
                return await self._async_create(self._node)
            errors["base"] = "no_action"
        return self.async_show_form(
            step_id="discovery_confirm",
            errors=errors,
            description_placeholders={"name": self._node},
        )


class ReceiverSubentryFlow(ConfigSubentryFlow):
    """Teach a new receiver (actuator), like Eldat's assistant."""

    def __init__(self) -> None:
        """Initialize."""
        self._data: dict[str, Any] = {}
        self._title = ""

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        """Step 1: name, operating mode, area, optional hand transmitter."""
        entry = self._get_entry()
        transmitters = [
            SelectOptionDict(value=f"{s.data[CONF_ADDRESS]:06x}", label=f"{s.title} ({s.data[CONF_ADDRESS]:06x})")
            for s in entry.subentries.values()
            if s.subentry_type == SUBENTRY_TRANSMITTER
        ]
        if user_input is not None:
            self._title = user_input[CONF_NAME].strip()
            self._data = {
                CONF_ADDRESS: new_address(_used_addresses(entry)),
                CONF_MODE: user_input[CONF_MODE],
                CONF_AREA: _area_name(self.hass, user_input.get(CONF_AREA)),
                CONF_FOLLOW: user_input.get(CONF_FOLLOW) or None,
            }
            return await self.async_step_program()

        schema: dict[Any, Any] = {
            vol.Required(CONF_NAME): TextSelector(),
            vol.Required(CONF_MODE, default=MODE_ON_OFF): SelectSelector(
                SelectSelectorConfig(options=MODES, translation_key="mode", mode=SelectSelectorMode.LIST)
            ),
            vol.Optional(CONF_AREA): AreaSelector(),
        }
        if transmitters:
            schema[vol.Optional(CONF_FOLLOW)] = SelectSelector(
                SelectSelectorConfig(options=transmitters, mode=SelectSelectorMode.DROPDOWN)
            )
        return self.async_show_form(step_id="user", data_schema=vol.Schema(schema))

    async def async_step_program(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        """Step 2: press the program button on the receiver, then we send button A."""
        errors: dict[str, str] = {}
        if user_input is not None:
            gateway: EasywaveGateway = self._get_entry().runtime_data
            try:
                await gateway.async_send(self._data[CONF_ADDRESS], "A", LEARN_REPEATS)
            except HomeAssistantError:
                errors["base"] = "send_failed"
            else:
                return await self.async_step_check()
        return self.async_show_form(
            step_id="program",
            data_schema=vol.Schema({}),
            errors=errors,
            description_placeholders={"name": self._title},
        )

    async def async_step_check(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        """Step 3: did the LED light up for about 4 seconds?"""
        return self.async_show_menu(
            step_id="check",
            menu_options=["finish", "program"],
            description_placeholders={"name": self._title},
        )

    async def async_step_finish(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        """Done: create the device."""
        return self.async_create_entry(
            title=self._title,
            data=self._data,
            unique_id=f"{self._data[CONF_ADDRESS]:06x}",
        )


class TransmitterSubentryFlow(ConfigSubentryFlow):
    """Learn an existing hand transmitter / wall switch by pressing one of its buttons."""

    def __init__(self) -> None:
        """Initialize."""
        self._task: asyncio.Task[str | None] | None = None
        self._address: str | None = None
        self._button = "A"

    async def _wait_for_press(self) -> tuple[str, str] | None:
        known = {f"{a:06x}" for a in _used_addresses(self._get_entry())}
        future: asyncio.Future[tuple[str, str]] = self.hass.loop.create_future()

        @callback
        def _event(event: Event) -> None:
            address = str(event.data.get("address", "")).lower()
            button = normalize_button(str(event.data.get("button", "")))
            if len(address) == 6 and address not in known and button and not future.done():
                future.set_result((address, button))

        unsub = self.hass.bus.async_listen(ESPHOME_EVENT, _event)
        try:
            return await asyncio.wait_for(future, TRANSMITTER_WAIT_SECONDS)
        except TimeoutError:
            return None
        finally:
            unsub()

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        """Wait until a button of an unknown transmitter is pressed."""
        if self._task is None:
            self._task = self.hass.async_create_task(self._wait_for_press())
        if not self._task.done():
            return self.async_show_progress(
                step_id="user",
                progress_action="wait_press",
                progress_task=self._task,
                description_placeholders={"seconds": str(TRANSMITTER_WAIT_SECONDS)},
            )
        found = self._task.result()
        self._task = None
        if found is None:
            return self.async_show_progress_done(next_step_id="timeout")
        self._address, self._button = found
        return self.async_show_progress_done(next_step_id="name")

    async def async_step_timeout(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        """Nothing received."""
        return self.async_abort(reason="no_press")

    async def async_step_name(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        """Name and area for the transmitter that was found."""
        assert self._address is not None
        if user_input is not None:
            return self.async_create_entry(
                title=user_input[CONF_NAME].strip(),
                data={
                    CONF_ADDRESS: int(self._address, 16),
                    CONF_AREA: _area_name(self.hass, user_input.get(CONF_AREA)),
                    CONF_BUTTONS: with_pair([], self._button),
                },
                unique_id=self._address,
            )
        return self.async_show_form(
            step_id="name",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_NAME, default=f"Handsender {self._address}"): TextSelector(),
                    vol.Optional(CONF_AREA): AreaSelector(),
                }
            ),
            description_placeholders={"address": self._address},
        )
