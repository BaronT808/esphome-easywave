import esphome.codegen as cg
from esphome.components import button
import esphome.config_validation as cv
from esphome.const import CONF_TYPE, ENTITY_CATEGORY_CONFIG

from . import (
    CHANNEL_SCHEMA,
    CONF_BUTTON,
    CONF_CHANNEL,
    CONF_EASYWAVE_ID,
    EasywaveComponent,
    easywave_ns,
    validate_button,
)

DEPENDENCIES = ["easywave"]

EasywaveLearnButton = easywave_ns.class_(
    "EasywaveLearnButton", button.Button, cg.Parented.template(EasywaveComponent)
)
EasywavePressButton = easywave_ns.class_(
    "EasywavePressButton", button.Button, cg.Parented.template(EasywaveComponent)
)
EasywaveCalibrateButton = easywave_ns.class_(
    "EasywaveCalibrateButton", button.Button, cg.Parented.template(EasywaveComponent)
)

CONFIG_SCHEMA = cv.typed_schema(
    {
        "learn": button.button_schema(
            EasywaveLearnButton, icon="mdi:link-plus", entity_category=ENTITY_CATEGORY_CONFIG
        ).extend(
            {
                cv.GenerateID(CONF_EASYWAVE_ID): cv.use_id(EasywaveComponent),
                cv.Required(CONF_CHANNEL): CHANNEL_SCHEMA,
            }
        ),
        # One button press on an own channel: receiver mode "impulse" (button A) or
        # "universal" (one entity per button A, b, c, D)
        "press": button.button_schema(EasywavePressButton, icon="mdi:gesture-tap-button").extend(
            {
                cv.GenerateID(CONF_EASYWAVE_ID): cv.use_id(EasywaveComponent),
                cv.Required(CONF_CHANNEL): CHANNEL_SCHEMA,
                cv.Optional(CONF_BUTTON, default="A"): validate_button,
            }
        ),
        "calibrate": button.button_schema(
            EasywaveCalibrateButton, icon="mdi:tune-vertical", entity_category=ENTITY_CATEGORY_CONFIG
        ).extend({cv.GenerateID(CONF_EASYWAVE_ID): cv.use_id(EasywaveComponent)}),
    },
    key=CONF_TYPE,
)


async def to_code(config):
    var = await button.new_button(config)
    await cg.register_parented(var, config[CONF_EASYWAVE_ID])
    if config[CONF_TYPE] == "learn":
        cg.add(var.set_channel(config[CONF_CHANNEL]))
    elif config[CONF_TYPE] == "press":
        cg.add(var.set_channel(config[CONF_CHANNEL]))
        cg.add(var.set_button(cg.RawExpression(f"'{config[CONF_BUTTON]}'")))
