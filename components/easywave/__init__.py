"""Easywave gateway for ESPHome: control Eldat Easywave actuators and receive
Easywave transmitters with an ESP32 and a CC1101 radio module.

Copyright (C) 2026 BaronT808 – GPL-3.0
"""

from esphome import automation, pins
import esphome.codegen as cg
from esphome.components import cc1101, remote_base
import esphome.config_validation as cv
from esphome.core import CORE
from esphome.const import CONF_ADDRESS, CONF_FREQUENCY, CONF_ID, CONF_NUMBER, CONF_TRIGGER_ID

CODEOWNERS = ["@BaronT808"]
DEPENDENCIES = ["cc1101", "remote_receiver"]
MULTI_CONF = False

CONF_EASYWAVE_ID = "easywave_id"
CONF_CC1101_ID = "cc1101_id"
CONF_RECEIVER_ID = "receiver_id"
CONF_TX_PIN = "tx_pin"
CONF_FREQUENCY_CORRECTION = "frequency_correction"
CONF_REPEATS = "repeats"
CONF_ON_RECEIVE = "on_receive"
CONF_ON_RELEASE = "on_release"
CONF_LISTEN = "listen"
CONF_API_ACTION = "api_action"
CONF_BUTTON = "button"
CONF_CHANNEL = "channel"

MAX_CHANNELS = 16
BUTTONS = ["A", "B", "C", "D"]

easywave_ns = cg.esphome_ns.namespace("easywave")
EasywaveComponent = easywave_ns.class_(
    "EasywaveComponent", cg.Component, remote_base.RemoteReceiverListener
)
ReceiveTrigger = automation.Trigger.template(cg.std_string, cg.std_string)
SendAction = easywave_ns.class_("SendAction", automation.Action)
StateListener = easywave_ns.class_("StateListener")


def validate_button(value):
    value = cv.string_strict(value)
    for b in BUTTONS:
        if value.lower() == b.lower():
            return b
    raise cv.Invalid(f"Button must be one of {', '.join(BUTTONS)}")


CONFIG_SCHEMA = cv.Schema(
    {
        cv.GenerateID(): cv.declare_id(EasywaveComponent),
        cv.GenerateID(CONF_CC1101_ID): cv.use_id(cc1101.CC1101Component),
        cv.GenerateID(CONF_RECEIVER_ID): cv.use_id(remote_base.RemoteReceiverBase),
        cv.Required(CONF_TX_PIN): pins.internal_gpio_output_pin_number,
        cv.Optional(CONF_FREQUENCY, default="868.3MHz"): cv.frequency,
        cv.Optional(CONF_FREQUENCY_CORRECTION, default=0): cv.All(
            cv.float_, cv.Range(min=-150, max=150)
        ),
        cv.Optional(CONF_REPEATS, default=10): cv.int_range(min=1, max=100),
        # Built-in Home Assistant action esphome.<device>_easywave_send(address, key, repeats)
        cv.Optional(CONF_API_ACTION, default=True): cv.boolean,
        cv.Optional(CONF_ON_RECEIVE): automation.validate_automation(
            {cv.GenerateID(CONF_TRIGGER_ID): cv.declare_id(ReceiveTrigger)}
        ),
        # Button of a transmitter released (no more telegrams for 0.4 s)
        cv.Optional(CONF_ON_RELEASE): automation.validate_automation(
            {cv.GenerateID(CONF_TRIGGER_ID): cv.declare_id(ReceiveTrigger)}
        ),
    }
).extend(cv.COMPONENT_SCHEMA)


async def to_code(config):
    var = cg.new_Pvariable(config[CONF_ID])
    await cg.register_component(var, config)
    radio = await cg.get_variable(config[CONF_CC1101_ID])
    cg.add(var.set_radio(radio))
    receiver = await cg.get_variable(config[CONF_RECEIVER_ID])
    remote_base.add_listener(receiver, var)
    cg.add(var.set_tx_pin(config[CONF_TX_PIN]))
    cg.add(var.set_frequency(config[CONF_FREQUENCY]))
    cg.add(var.set_initial_correction(config[CONF_FREQUENCY_CORRECTION]))
    cg.add(var.set_repeats(config[CONF_REPEATS]))
    if config[CONF_API_ACTION] and "api" in CORE.config:
        # Same switches as "custom_services: true" under api:, so the user does not need to set it
        cg.add_define("USE_API_USER_DEFINED_ACTIONS")
        cg.add_define("USE_API_CUSTOM_SERVICES")
        cg.add_define("USE_EASYWAVE_API_ACTION")
    for key, getter in ((CONF_ON_RECEIVE, var.get_receive_trigger), (CONF_ON_RELEASE, var.get_release_trigger)):
        for conf in config.get(key, []):
            await automation.build_automation(
                getter(), [(cg.std_string, "address"), (cg.std_string, "button")], conf
            )


SEND_SCHEMA = cv.Schema(
    {
        cv.GenerateID(): cv.use_id(EasywaveComponent),
        cv.Required(CONF_ADDRESS): cv.templatable(cv.hex_int_range(min=0, max=0x3FFFFF)),
        cv.Required(CONF_BUTTON): cv.templatable(validate_button),
        cv.Optional(CONF_REPEATS, default=0): cv.templatable(cv.int_range(min=0, max=100)),
    }
)


@automation.register_action("easywave.send", SendAction, SEND_SCHEMA, synchronous=True)
async def send_action_to_code(config, action_id, template_arg, args):
    var = cg.new_Pvariable(action_id, template_arg)
    await cg.register_parented(var, config[CONF_ID])
    t = await cg.templatable(config[CONF_ADDRESS], args, cg.uint32)
    cg.add(var.set_address(t))
    t = await cg.templatable(config[CONF_BUTTON], args, cg.std_string)
    cg.add(var.set_button(t))
    t = await cg.templatable(config[CONF_REPEATS], args, cg.int_)
    cg.add(var.set_repeats(t))
    return var


CHANNEL_SCHEMA = cv.int_range(min=1, max=MAX_CHANNELS)

# Addresses of hand transmitters an entity follows, e.g. [0x3e2e50]
LISTEN_SCHEMA = cv.ensure_list(cv.hex_int_range(min=0, max=0x3FFFFF))


# switch / cover: either an own channel or the address of an existing transmitter
TARGET_SCHEMA = {
    cv.Optional(CONF_CHANNEL): CHANNEL_SCHEMA,
    cv.Optional(CONF_ADDRESS): cv.hex_int_range(min=0, max=0x3FFFFF),
}
validate_target = cv.has_exactly_one_key(CONF_CHANNEL, CONF_ADDRESS)


def set_target(var, config):
    if CONF_CHANNEL in config:
        cg.add(var.set_channel(config[CONF_CHANNEL]))
    else:
        cg.add(var.set_address(config[CONF_ADDRESS]))


async def register_listener(var, config):
    """Let an entity follow the transmitters listed under listen: (and its own address:)."""
    addresses = list(config.get(CONF_LISTEN, []))
    if CONF_ADDRESS in config and config[CONF_ADDRESS] not in addresses:
        addresses.append(config[CONF_ADDRESS])
    if not addresses:
        return
    for address in addresses:
        cg.add(var.add_listen_address(address))
    parent = await cg.get_variable(config[CONF_EASYWAVE_ID])
    cg.add(parent.register_state_listener(var))
