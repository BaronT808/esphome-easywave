import esphome.codegen as cg
from esphome.components import number
import esphome.config_validation as cv
from esphome.const import ENTITY_CATEGORY_CONFIG

from . import CONF_EASYWAVE_ID, EasywaveComponent, easywave_ns

DEPENDENCIES = ["easywave"]

FrequencyCorrectionNumber = easywave_ns.class_(
    "FrequencyCorrectionNumber", number.Number, cg.Parented.template(EasywaveComponent)
)

CONFIG_SCHEMA = number.number_schema(
    FrequencyCorrectionNumber,
    icon="mdi:sine-wave",
    unit_of_measurement="kHz",
    entity_category=ENTITY_CATEGORY_CONFIG,
).extend(
    {
        cv.GenerateID(CONF_EASYWAVE_ID): cv.use_id(EasywaveComponent),
    }
)


async def to_code(config):
    var = await number.new_number(config, min_value=-150, max_value=150, step=1)
    await cg.register_parented(var, config[CONF_EASYWAVE_ID])
    parent = await cg.get_variable(config[CONF_EASYWAVE_ID])
    cg.add(parent.set_correction_number(var))
