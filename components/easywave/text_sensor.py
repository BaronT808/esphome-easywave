import esphome.codegen as cg
from esphome.components import text_sensor
import esphome.config_validation as cv
from esphome.const import CONF_TYPE, ENTITY_CATEGORY_DIAGNOSTIC

from . import CONF_EASYWAVE_ID, EasywaveComponent

DEPENDENCIES = ["easywave"]

CONFIG_SCHEMA = cv.typed_schema(
    {
        "last_received": text_sensor.text_sensor_schema(icon="mdi:remote").extend(
            {cv.GenerateID(CONF_EASYWAVE_ID): cv.use_id(EasywaveComponent)}
        ),
        "calibration": text_sensor.text_sensor_schema(
            icon="mdi:tune-vertical", entity_category=ENTITY_CATEGORY_DIAGNOSTIC
        ).extend({cv.GenerateID(CONF_EASYWAVE_ID): cv.use_id(EasywaveComponent)}),
        # Guides through teaching a channel (what is being sent, what to check at the actuator)
        "learn": text_sensor.text_sensor_schema(
            icon="mdi:link-plus", entity_category=ENTITY_CATEGORY_DIAGNOSTIC
        ).extend({cv.GenerateID(CONF_EASYWAVE_ID): cv.use_id(EasywaveComponent)}),
    },
    key=CONF_TYPE,
)


async def to_code(config):
    var = await text_sensor.new_text_sensor(config)
    parent = await cg.get_variable(config[CONF_EASYWAVE_ID])
    if config[CONF_TYPE] == "last_received":
        cg.add(parent.set_last_received_sensor(var))
    elif config[CONF_TYPE] == "calibration":
        cg.add(parent.set_calibration_sensor(var))
    else:
        cg.add(parent.set_learn_sensor(var))
