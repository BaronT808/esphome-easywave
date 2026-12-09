import esphome.codegen as cg
from esphome.components import switch
import esphome.config_validation as cv

from . import CHANNEL_SCHEMA, CONF_CHANNEL, CONF_EASYWAVE_ID, EasywaveComponent, easywave_ns

DEPENDENCIES = ["easywave"]

EasywaveSwitch = easywave_ns.class_("EasywaveSwitch", switch.Switch, cg.Parented.template(EasywaveComponent))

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
        }
    )
)


async def to_code(config):
    var = await switch.new_switch(config)
    await cg.register_parented(var, config[CONF_EASYWAVE_ID])
    cg.add(var.set_channel(config[CONF_CHANNEL]))
