"""Tests for the easywave_esp Home Assistant integration (gateway mocked)."""

from homeassistant import config_entries
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.service_info.zeroconf import ZeroconfServiceInfo
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.easywave_esp.const import DOMAIN, LEARN_REPEATS

SERVICE = "easywave_gateway_easywave_send"


def _mock_gateway(hass: HomeAssistant, action: bool = True) -> list[dict]:
    sent: list[dict] = []
    MockConfigEntry(domain="esphome", title="Easywave Gateway", data={"device_name": "easywave-gateway"}).add_to_hass(
        hass
    )
    if not action:
        return sent

    async def handler(call: ServiceCall) -> None:
        sent.append(dict(call.data))

    hass.services.async_register("esphome", SERVICE, handler)
    return sent


async def _setup_gateway(hass: HomeAssistant):
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"device": "easywave-gateway"})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    return result["result"]


async def _teach(hass, entry, name, mode, follow=None):
    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, "receiver"), context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    data = {"name": name, "mode": mode}
    if follow:
        data["follow_address"] = follow
    result = await hass.config_entries.subentries.async_configure(result["flow_id"], data)
    assert result["step_id"] == "program"
    result = await hass.config_entries.subentries.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.MENU
    result = await hass.config_entries.subentries.async_configure(result["flow_id"], {"next_step_id": "finish"})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    return result


async def test_no_esphome(hass: HomeAssistant) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "no_esphome"


async def test_device_without_action(hass: HomeAssistant) -> None:
    _mock_gateway(hass, action=False)
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"device": "easywave-gateway"})
    assert result["type"] is FlowResultType.FORM and result["errors"] == {"base": "no_action"}


async def test_zeroconf_discovery(hass: HomeAssistant) -> None:
    _mock_gateway(hass)
    info = ZeroconfServiceInfo(
        ip_address=None,
        ip_addresses=[],
        port=6053,
        hostname="easywave-gateway.local.",
        type="_esphomelib._tcp.local.",
        name="easywave-gateway._esphomelib._tcp.local.",
        properties={},
    )
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_ZEROCONF}, data=info
    )
    assert result["type"] is FlowResultType.FORM and result["step_id"] == "discovery_confirm"
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == {"send_service": SERVICE}


async def test_teach_switch_and_control(hass: HomeAssistant) -> None:
    sent = _mock_gateway(hass)
    entry = await _setup_gateway(hass)
    await _teach(hass, entry, "Terrasse", "on_off")

    assert len(sent) == 1 and sent[0]["key"] == "A" and sent[0]["repeats"] == LEARN_REPEATS
    address = sent[0]["address"]

    state = hass.states.get("switch.terrasse")
    assert state is not None
    assert state.attributes["easywave_address"] == f"{address:06x}"

    await hass.services.async_call("switch", "turn_off", {"entity_id": "switch.terrasse"}, blocking=True)
    assert sent[-1] == {"address": address, "key": "b", "repeats": 0}
    assert hass.states.get("switch.terrasse").state == "off"
    await hass.services.async_call("switch", "turn_on", {"entity_id": "switch.terrasse"}, blocking=True)
    assert sent[-1]["key"] == "A"
    assert hass.states.get("switch.terrasse").state == "on"

    devices = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
    assert [d.name for d in devices] == ["Terrasse"]


async def test_teach_retry_sends_again(hass: HomeAssistant) -> None:
    sent = _mock_gateway(hass)
    entry = await _setup_gateway(hass)
    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, "receiver"), context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.subentries.async_configure(result["flow_id"], {"name": "X", "mode": "impulse"})
    result = await hass.config_entries.subentries.async_configure(result["flow_id"], {})
    result = await hass.config_entries.subentries.async_configure(result["flow_id"], {"next_step_id": "program"})
    assert result["step_id"] == "program"
    result = await hass.config_entries.subentries.async_configure(result["flow_id"], {})
    assert len(sent) == 2 and sent[0]["address"] == sent[1]["address"]


async def test_cover_and_universal(hass: HomeAssistant) -> None:
    sent = _mock_gateway(hass)
    entry = await _setup_gateway(hass)
    await _teach(hass, entry, "Markise", "up_stop_down")
    await _teach(hass, entry, "Tor", "universal")

    await hass.services.async_call("cover", "close_cover", {"entity_id": "cover.markise"}, blocking=True)
    assert sent[-1]["key"] == "b"
    await hass.services.async_call("cover", "stop_cover", {"entity_id": "cover.markise"}, blocking=True)
    assert sent[-1]["key"] == "c"
    assert hass.states.get("cover.markise").state == "closed"

    ents = [e.entity_id for e in er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)]
    buttons = sorted(e for e in ents if e.startswith("button.tor"))
    assert len(buttons) == 4, ents
    await hass.services.async_call("button", "press", {"entity_id": buttons[-1]}, blocking=True)
    assert sent[-1]["key"] in ("A", "b", "c", "D")


async def test_transmitter_and_follow(hass: HomeAssistant) -> None:
    sent = _mock_gateway(hass)
    entry = await _setup_gateway(hass)

    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, "transmitter"), context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.SHOW_PROGRESS
    hass.bus.async_fire("esphome.easywave", {"address": "3e2e50", "button": "A"})
    await hass.async_block_till_done()
    result = await hass.config_entries.subentries.async_configure(result["flow_id"])
    assert result["type"] is FlowResultType.FORM and result["step_id"] == "name"
    result = await hass.config_entries.subentries.async_configure(result["flow_id"], {"name": "Handsender Flur"})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()

    await _teach(hass, entry, "Licht", "on_off", follow="3e2e50")

    hass.bus.async_fire("esphome.easywave", {"address": "3e2e50", "button": "b"})
    await hass.async_block_till_done()
    assert hass.states.get("switch.licht").state == "off"
    ev = hass.states.get("event.handsender_flur_tastendruck") or hass.states.get("event.handsender_flur_button_press")
    assert ev is not None and ev.attributes["event_type"] == "press_b"
    hass.bus.async_fire("esphome.easywave", {"address": "3e2e50", "button": "A"})
    await hass.async_block_till_done()
    assert hass.states.get("switch.licht").state == "on"

    # the hand transmitter's buttons can be pressed from HA (send with its address)
    ents = [e.entity_id for e in er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)]
    tx_buttons = sorted(e for e in ents if e.startswith("button.handsender_flur"))
    assert len(tx_buttons) == 2, ents  # pressed A -> A and B
    await hass.services.async_call("button", "press", {"entity_id": tx_buttons[1]}, blocking=True)
    assert sent[-1]["address"] == 0x3E2E50 and sent[-1]["key"] in ("A", "b", "c", "D")


async def test_unload(hass: HomeAssistant) -> None:
    _mock_gateway(hass)
    entry = await _setup_gateway(hass)
    await _teach(hass, entry, "A", "heating")
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_transmitter_new_button_added(hass: HomeAssistant) -> None:
    _mock_gateway(hass)
    entry = await _setup_gateway(hass)
    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, "transmitter"), context={"source": config_entries.SOURCE_USER}
    )
    hass.bus.async_fire("esphome.easywave", {"address": "123456", "button": "B"})
    await hass.async_block_till_done()
    result = await hass.config_entries.subentries.async_configure(result["flow_id"])
    result = await hass.config_entries.subentries.async_configure(result["flow_id"], {"name": "Wand"})
    await hass.async_block_till_done()
    sub = next(iter(entry.subentries.values()))
    assert sub.data["buttons"] == ["A", "b"]

    hass.bus.async_fire("esphome.easywave", {"address": "123456", "button": "C"})
    await hass.async_block_till_done()
    sub = next(iter(entry.subentries.values()))
    assert sub.data["buttons"] == ["A", "b", "c", "D"]
    ents = [e.entity_id for e in er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)]
    assert len([e for e in ents if e.startswith("button.wand")]) == 4, ents
    ev = next(e for e in ents if e.startswith("event.wand"))
    assert hass.states.get(ev).attributes["event_types"] == ["press_a", "press_b", "press_c", "press_d"]
