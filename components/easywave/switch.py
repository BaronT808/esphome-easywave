import esphome.codegen as cg
from esphome.components import switch
import esphome.config_validation as cv

from . import (
    CHANNEL_SCHEMA,
    CONF_CHANNEL,
    CONF_EASYWAVE_ID,
    CONF_LISTEN,
    LISTEN_SCHEMA,
    EasywaveComponent,
    StateListener,
    easywave_ns,
    register_listener,
)

DEPENDENCIES = ["easywave"]

CONF_REPEAT_INTERVAL = "repeat_interval"

EasywaveSwitch = easywave_ns.class_(
    "EasywaveSwitch", switch.Switch, cg.Component, cg.Parented.template(EasywaveComponent), StateListener
)

CONFIG_SCHEMA = (
    switch.switch_schema(
        EasywaveSwitch,
        icon="mdi:light-switch",
        block_inverted=True,
        default_restore_mode="DISABLED",
    )
    .extend(
        {
            cv.GenerateID(CONF_EASYWAVE_ID): cv.use_id(EasywaveComponent),
            cv.Required(CONF_CHANNEL): CHANNEL_SCHEMA,
            # Hand transmitters that also switch this actuator: state in HA follows them (A = on, b = off)
            cv.Optional(CONF_LISTEN): LISTEN_SCHEMA,
            # Heating actuators: send the last state again regularly, e.g. 4h (Eldat: every 4 hours)
            cv.Optional(CONF_REPEAT_INTERVAL): cv.All(
                cv.positive_time_period_milliseconds,
                cv.Range(min=cv.TimePeriod(minutes=1)),
            ),
        }
    )
    .extend(cv.COMPONENT_SCHEMA)
)


async def to_code(config):
    var = await switch.new_switch(config)
    await cg.register_component(var, config)
    await cg.register_parented(var, config[CONF_EASYWAVE_ID])
    cg.add(var.set_channel(config[CONF_CHANNEL]))
    if CONF_REPEAT_INTERVAL in config:
        cg.add(var.set_repeat_interval(config[CONF_REPEAT_INTERVAL]))
    await register_listener(var, config)
