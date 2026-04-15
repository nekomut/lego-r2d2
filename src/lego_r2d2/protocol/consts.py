"""LWP3 (LEGO Wireless Protocol 3.0) の定数定義.

参照: https://lego.github.io/lego-ble-wireless-protocol-docs/
"""

from __future__ import annotations

from enum import IntEnum, unique

# ---------------------------------------------------------------------------
# GATT UUIDs
# ---------------------------------------------------------------------------

LWP3_HUB_SERVICE_UUID = "00001623-1212-efde-1623-785feabcd123"
LWP3_HUB_CHARACTERISTIC_UUID = "00001624-1212-efde-1623-785feabcd123"


# ---------------------------------------------------------------------------
# Message Types
# ---------------------------------------------------------------------------


@unique
class MessageType(IntEnum):
    HUB_PROPERTIES = 0x01
    HUB_ACTIONS = 0x02
    HUB_ALERTS = 0x03
    HUB_ATTACHED_IO = 0x04
    GENERIC_ERROR = 0x05
    HW_NETWORK_COMMANDS = 0x08
    FW_UPDATE_GO_INTO_BOOT = 0x10
    FW_UPDATE_LOCK_MEMORY = 0x11
    FW_UPDATE_LOCK_STATUS = 0x12
    PORT_INFO_REQUEST = 0x21
    PORT_MODE_INFO_REQUEST = 0x22
    PORT_INPUT_FMT_SETUP_SINGLE = 0x41
    PORT_INPUT_FMT_SETUP_COMBINED = 0x42
    PORT_INFO = 0x43
    PORT_MODE_INFO = 0x44
    PORT_VALUE_SINGLE = 0x45
    PORT_VALUE_COMBINED = 0x46
    PORT_INPUT_FMT_SINGLE = 0x47
    PORT_INPUT_FMT_COMBINED = 0x48
    VIRTUAL_PORT_SETUP = 0x61
    PORT_OUTPUT_COMMAND = 0x81
    PORT_OUTPUT_FEEDBACK = 0x82


# ---------------------------------------------------------------------------
# Device Types (I/O Type IDs)
# ---------------------------------------------------------------------------


@unique
class DeviceType(IntEnum):
    UNKNOWN = 0x0000
    MOTOR = 0x0001
    SYSTEM_TRAIN_MOTOR = 0x0002
    BUTTON = 0x0005
    LED_LIGHT = 0x0008
    VOLTAGE = 0x0014
    CURRENT = 0x0015
    PIEZO_SOUND = 0x0016
    RGB_LIGHT = 0x0017
    TILT_EXTERNAL = 0x0022
    MOTION_SENSOR = 0x0023
    VISION_SENSOR = 0x0025
    MOTOR_EXTERNAL_TACHO = 0x0026
    MOTOR_INTERNAL_TACHO = 0x0027
    TILT_INTERNAL = 0x0028


# ---------------------------------------------------------------------------
# Port IDs (Move Hub)
# ---------------------------------------------------------------------------


@unique
class PortID(IntEnum):
    A = 0x00
    B = 0x01
    C = 0x02
    D = 0x03
    AB = 0x10  # virtual paired port
    LED = 0x32
    TILT_SENSOR = 0x3A
    CURRENT = 0x3B
    VOLTAGE = 0x3C


# ---------------------------------------------------------------------------
# Colors
# ---------------------------------------------------------------------------


@unique
class Color(IntEnum):
    BLACK = 0x00
    PINK = 0x01
    PURPLE = 0x02
    BLUE = 0x03
    LIGHTBLUE = 0x04
    CYAN = 0x05
    GREEN = 0x06
    YELLOW = 0x07
    ORANGE = 0x08
    RED = 0x09
    WHITE = 0x0A
    NONE = 0xFF


# ---------------------------------------------------------------------------
# Hub Properties
# ---------------------------------------------------------------------------


@unique
class HubProperty(IntEnum):
    ADVERTISE_NAME = 0x01
    BUTTON = 0x02
    FW_VERSION = 0x03
    HW_VERSION = 0x04
    RSSI = 0x05
    BATTERY_VOLTAGE_PERCENT = 0x06
    BATTERY_TYPE = 0x07
    MANUFACTURER = 0x08
    RADIO_FW_VERSION = 0x09
    LWP_VERSION = 0x0A
    SYSTEM_TYPE_ID = 0x0B
    HW_NETWORK_ID = 0x0C
    PRIMARY_MAC = 0x0D
    SECONDARY_MAC = 0x0E
    HW_NETWORK_FAMILY = 0x0F


@unique
class HubPropertyOperation(IntEnum):
    SET = 0x01
    ENABLE_UPDATES = 0x02
    DISABLE_UPDATES = 0x03
    RESET = 0x04
    REQUEST_UPDATE = 0x05
    UPDATE = 0x06


# ---------------------------------------------------------------------------
# Hub Actions
# ---------------------------------------------------------------------------


@unique
class HubAction(IntEnum):
    SWITCH_OFF = 0x01
    DISCONNECT = 0x02
    VCC_PORT_CONTROL_ON = 0x03
    VCC_PORT_CONTROL_OFF = 0x04
    ACTIVATE_BUSY_INDICATION = 0x05
    RESET_BUSY_INDICATION = 0x06
    WILL_SWITCH_OFF = 0x30
    WILL_DISCONNECT = 0x31
    WILL_GO_INTO_BOOT_MODE = 0x32


# ---------------------------------------------------------------------------
# Hub Alerts
# ---------------------------------------------------------------------------


@unique
class AlertType(IntEnum):
    LOW_VOLTAGE = 0x01
    HIGH_CURRENT = 0x02
    LOW_SIGNAL_STRENGTH = 0x03
    OVER_POWER_CONDITION = 0x04


@unique
class AlertOperation(IntEnum):
    ENABLE_UPDATES = 0x01
    DISABLE_UPDATES = 0x02
    REQUEST_UPDATE = 0x03
    UPDATE = 0x04


@unique
class AlertPayload(IntEnum):
    OK = 0x00
    ALERT = 0xFF


# ---------------------------------------------------------------------------
# Hub Attached I/O Events
# ---------------------------------------------------------------------------


@unique
class IOEvent(IntEnum):
    DETACHED = 0x00
    ATTACHED = 0x01
    ATTACHED_VIRTUAL = 0x02


# ---------------------------------------------------------------------------
# Port Output Command
# ---------------------------------------------------------------------------


@unique
class PortOutputSubCommand(IntEnum):
    START_POWER = 0x01
    START_POWER_2 = 0x02
    SET_ACC_TIME = 0x05
    SET_DEC_TIME = 0x06
    START_SPEED = 0x07
    START_SPEED_2 = 0x08
    START_SPEED_FOR_TIME = 0x09
    START_SPEED_FOR_TIME_2 = 0x0A
    START_SPEED_FOR_DEGREES = 0x0B
    START_SPEED_FOR_DEGREES_2 = 0x0C
    GOTO_ABSOLUTE_POSITION = 0x0D
    GOTO_ABSOLUTE_POSITION_2 = 0x0E
    WRITE_DIRECT_MODE_DATA = 0x51
    SET_PRESET_ENCODER = 0x14


@unique
class MotorEndState(IntEnum):
    FLOAT = 0x00
    HOLD = 0x7E
    BRAKE = 0x7F


# ---------------------------------------------------------------------------
# Port Output Feedback
# ---------------------------------------------------------------------------


@unique
class PortOutputFeedbackStatus(IntEnum):
    BUFFER_EMPTY_IN_PROGRESS = 0x01
    BUFFER_EMPTY_COMPLETED = 0x02
    CURRENT_COMMAND_DISCARDED = 0x04
    IDLE = 0x08
    BUSY = 0x10


# ---------------------------------------------------------------------------
# Generic Error Codes
# ---------------------------------------------------------------------------


@unique
class ErrorCode(IntEnum):
    ACK = 0x01
    MACK = 0x02
    BUFFER_OVERFLOW = 0x03
    TIMEOUT = 0x04
    COMMAND_NOT_RECOGNIZED = 0x05
    INVALID_USE = 0x06
    OVERCURRENT = 0x07
    INTERNAL_ERROR = 0x08


# ---------------------------------------------------------------------------
# Port Information Types (0x21 request / 0x43 response)
# ---------------------------------------------------------------------------


@unique
class PortInfoType(IntEnum):
    PORT_VALUE = 0x00
    MODE_INFO = 0x01
    POSSIBLE_MODE_COMBINATIONS = 0x02


# ---------------------------------------------------------------------------
# Port Mode Information Types (0x22 request / 0x44 response)
# ---------------------------------------------------------------------------


@unique
class PortModeInfoType(IntEnum):
    NAME = 0x00
    RAW = 0x01
    PCT = 0x02
    SI = 0x03
    SYMBOL = 0x04
    MAPPING = 0x05
    VALUE_FORMAT = 0x80
