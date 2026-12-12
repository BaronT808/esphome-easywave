import esphome.codegen as cg
from esphome.components import event
import esphome.config_validation as cv
from esphome.const import CONF_ADDRESS

from . import BUTTONS, CONF_EASYWAVE_ID, EasywaveComponent, StateListener, easywave_ns

DEPENDENCIES = ["easywave"]

CONF_RELEASE = "release"

EasywaveEvent = easywave_ns.class_("EasywaveEvent", event.Event, StateListener)

# One entity per hand transmitter: every button press is an event of type "A", "b", "c" or "D"
# (optionally "released" when the button is let go).
CONFIG_SCHEMA = event.event_schema(EasywaveEvent, icon="mdi:remote", device_class="button").extend(
    {
        cv.GenerateID(CONF_EASYWAVE_ID): cv.use_id(EasywaveComponent),
        cv.Required(CONF_ADDRESS): cv.hex_int_range(min=0, max=0x3FFFFF),
        cv.Optional(CONF_RELEASE, default=False): cv.boolean,
    }
)


async def to_code(config):
    types = list(BUTTONS) + (["released"] if config[CONF_RELEASE] else [])
    var = await event.new_event(config, event_types=types)
    cg.add(var.add_listen_address(config[CONF_ADDRESS]))
    cg.add(var.set_report_release(config[CONF_RELEASE]))
    parent = await cg.get_variable(config[CONF_EASYWAVE_ID])
    cg.add(parent.register_state_listener(var))
