import esphome.codegen as cg
from esphome.components import cover
import esphome.config_validation as cv
from esphome.const import CONF_MODE

from . import (
    TARGET_SCHEMA,
    set_target,
    validate_target,
    CONF_EASYWAVE_ID,
    CONF_LISTEN,
    LISTEN_SCHEMA,
    EasywaveComponent,
    StateListener,
    easywave_ns,
    register_listener,
)

DEPENDENCIES = ["easywave"]

EasywaveCover = easywave_ns.class_(
    "EasywaveCover", cover.Cover, cg.Parented.template(EasywaveComponent), StateListener
)

# Operating modes of Eldat receivers (as in Eldat's own Home Assistant integration):
#   up_down       AUF/ZU, 2 buttons:        A = open, b = close
#   up_stop_down  AUF/STOPP/ZU, 3 buttons:  A = open, b = close, c = stop
MODES = {"up_down": False, "up_stop_down": True}

CONFIG_SCHEMA = cover.cover_schema(EasywaveCover, device_class="shutter").extend(
    {
        cv.GenerateID(CONF_EASYWAVE_ID): cv.use_id(EasywaveComponent),
        # channel: 1..16 (own virtual transmitter) or address: 0x3e2e50 (act as an existing transmitter)
        **TARGET_SCHEMA,
        cv.Optional(CONF_MODE, default="up_down"): cv.one_of(*MODES, lower=True),
        # Hand transmitters that also move this blind: state in HA follows their buttons
        cv.Optional(CONF_LISTEN): LISTEN_SCHEMA,
    }
).add_extra(validate_target)


async def to_code(config):
    var = await cover.new_cover(config)
    await cg.register_parented(var, config[CONF_EASYWAVE_ID])
    set_target(var, config)
    cg.add(var.set_has_stop(MODES[config[CONF_MODE]]))
    await register_listener(var, config)
