"""Constants for the Easywave ESP Gateway integration.

Copyright (C) 2026 BaronT808 - GPL-3.0
"""

DOMAIN = "easywave_esp"

# Event that the ESPHome easywave component fires for every received button press
ESPHOME_EVENT = "esphome.easywave"
# Suffix of the ESPHome action that the gateway YAML defines (api: actions: easywave_send)
SEND_ACTION_SUFFIX = "easywave_send"

CONF_SEND_SERVICE = "send_service"
CONF_ADDRESS = "address"
CONF_MODE = "mode"
CONF_AREA = "area"
CONF_FOLLOW = "follow_address"
CONF_BUTTONS = "buttons"

SUBENTRY_RECEIVER = "receiver"
SUBENTRY_TRANSMITTER = "transmitter"

# Operating modes of a receiver (same names and button use as Eldat's integration)
MODE_IMPULSE = "impulse"  # 1 button: A
MODE_ON_OFF = "on_off"  # A = on, b = off
MODE_UP_DOWN = "up_down"  # A = open, b = close
MODE_UP_STOP_DOWN = "up_stop_down"  # A = open, b = close, c = stop
MODE_HEATING = "heating"  # like on_off, last state sent again every 4 hours
MODE_UNIVERSAL = "universal"  # 4 buttons A, b, c, D
MODES = [
    MODE_ON_OFF,
    MODE_UP_DOWN,
    MODE_UP_STOP_DOWN,
    MODE_IMPULSE,
    MODE_UNIVERSAL,
    MODE_HEATING,
]

BUTTONS = ["A", "b", "c", "D"]

LEARN_REPEATS = 80  # about 3 seconds, like holding a transmitter button
HEATING_RESEND_HOURS = 4
TRANSMITTER_WAIT_SECONDS = 60

SIGNAL_RECEIVED = f"{DOMAIN}_received_{{}}"  # format with the 6-digit hex address
