"""protocol/messages.py のテスト."""

from __future__ import annotations

import struct

from lego_r2d2.protocol.consts import (
    DeviceType,
    ErrorCode,
    HubAction,
    HubProperty,
    HubPropertyOperation,
    IOEvent,
    MessageType,
    PortOutputSubCommand,
)
from lego_r2d2.protocol.messages import (
    MsgGenericError,
    MsgHubActionRequest,
    MsgHubAttachedIO,
    MsgHubProperties,
    MsgHubPropertiesRequest,
    MsgPortInputFmtSetupSingle,
    MsgPortOutput,
    MsgPortOutputFeedback,
    MsgPortValueSingle,
    MsgVirtualPortSetup,
)


class TestDownstreamMessages:
    def test_hub_action_encode(self) -> None:
        msg = MsgHubActionRequest(action=HubAction.DISCONNECT)
        data = msg.encode()
        assert data[0] == 4  # length
        assert data[1] == 0x00  # hub_id
        assert data[2] == MessageType.HUB_ACTIONS
        assert data[3] == HubAction.DISCONNECT

    def test_hub_properties_request_encode(self) -> None:
        msg = MsgHubPropertiesRequest(
            prop=HubProperty.FW_VERSION,
            operation=HubPropertyOperation.REQUEST_UPDATE,
        )
        data = msg.encode()
        assert data[2] == MessageType.HUB_PROPERTIES
        assert data[3] == HubProperty.FW_VERSION
        assert data[4] == HubPropertyOperation.REQUEST_UPDATE

    def test_port_input_fmt_setup_encode(self) -> None:
        msg = MsgPortInputFmtSetupSingle(port=0x00, mode=0x02, delta=5, notify=True)
        data = msg.encode()
        assert data[2] == MessageType.PORT_INPUT_FMT_SETUP_SINGLE
        assert data[3] == 0x00  # port
        assert data[4] == 0x02  # mode
        # delta is 4 bytes LE
        delta = struct.unpack("<I", data[5:9])[0]
        assert delta == 5
        assert data[9] == 1  # notify enabled

    def test_port_output_encode(self) -> None:
        params = struct.pack("<BB", 0x00, 0x06)  # mode=COLOR, color=GREEN
        msg = MsgPortOutput(
            port=0x32,
            subcommand=PortOutputSubCommand.WRITE_DIRECT_MODE_DATA,
            params=params,
            wait_complete=True,
        )
        data = msg.encode()
        assert data[2] == MessageType.PORT_OUTPUT_COMMAND
        assert data[3] == 0x32  # port (LED)
        assert data[4] == 0x11  # flags: STARTUP_EXECUTE | COMPLETION_FEEDBACK
        assert data[5] == PortOutputSubCommand.WRITE_DIRECT_MODE_DATA

    def test_virtual_port_setup_connect(self) -> None:
        msg = MsgVirtualPortSetup(connect=True, port_a=0x00, port_b=0x01)
        data = msg.encode()
        assert data[2] == MessageType.VIRTUAL_PORT_SETUP
        assert data[3] == 0x01  # connect
        assert data[4] == 0x00  # port_a
        assert data[5] == 0x01  # port_b

    def test_virtual_port_setup_disconnect(self) -> None:
        msg = MsgVirtualPortSetup(connect=False, virtual_port=0x10)
        data = msg.encode()
        assert data[3] == 0x00  # disconnect
        assert data[4] == 0x10  # virtual_port


class TestUpstreamMessages:
    def test_hub_attached_io_attached(self) -> None:
        payload = bytes([0x00, IOEvent.ATTACHED]) + struct.pack(
            "<H", DeviceType.MOTOR_INTERNAL_TACHO
        )
        msg = MsgHubAttachedIO.decode(payload)
        assert msg.port == 0x00
        assert msg.event == IOEvent.ATTACHED
        assert msg.device_type == DeviceType.MOTOR_INTERNAL_TACHO

    def test_hub_attached_io_detached(self) -> None:
        payload = bytes([0x02, IOEvent.DETACHED])
        msg = MsgHubAttachedIO.decode(payload)
        assert msg.port == 0x02
        assert msg.event == IOEvent.DETACHED
        assert msg.device_type is None

    def test_hub_attached_io_virtual(self) -> None:
        payload = (
            bytes([0x10, IOEvent.ATTACHED_VIRTUAL])
            + struct.pack("<H", DeviceType.MOTOR_INTERNAL_TACHO)
            + bytes([0x00, 0x01])
        )
        msg = MsgHubAttachedIO.decode(payload)
        assert msg.port == 0x10
        assert msg.event == IOEvent.ATTACHED_VIRTUAL
        assert msg.port_a == 0x00
        assert msg.port_b == 0x01

    def test_hub_properties_decode(self) -> None:
        payload = bytes([
            HubProperty.BATTERY_VOLTAGE_PERCENT,
            HubPropertyOperation.UPDATE,
            75,
        ])
        msg = MsgHubProperties.decode(payload)
        assert msg.prop == HubProperty.BATTERY_VOLTAGE_PERCENT
        assert msg.value == bytes([75])

    def test_generic_error_decode(self) -> None:
        payload = bytes([MessageType.PORT_OUTPUT_COMMAND, ErrorCode.COMMAND_NOT_RECOGNIZED])
        msg = MsgGenericError.decode(payload)
        assert msg.command_type == MessageType.PORT_OUTPUT_COMMAND
        assert msg.error_code == ErrorCode.COMMAND_NOT_RECOGNIZED

    def test_port_value_single_decode(self) -> None:
        value_bytes = struct.pack("<i", -45)
        payload = bytes([0x00]) + value_bytes
        msg = MsgPortValueSingle.decode(payload)
        assert msg.port == 0x00
        assert msg.value == value_bytes

    def test_port_output_feedback_completed(self) -> None:
        payload = bytes([0x00, 0x02])  # BUFFER_EMPTY_COMPLETED
        msg = MsgPortOutputFeedback.decode(payload)
        assert msg.port == 0x00
        assert msg.completed is True

    def test_port_output_feedback_in_progress(self) -> None:
        payload = bytes([0x01, 0x01])  # BUFFER_EMPTY_IN_PROGRESS
        msg = MsgPortOutputFeedback.decode(payload)
        assert msg.completed is False
