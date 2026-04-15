"""MoveHub の Phase 2 機能テスト — HubProperties応答, HubAlert, Button."""

from __future__ import annotations

import struct

from lego_r2d2.protocol.consts import (
    AlertOperation,
    AlertPayload,
    AlertType,
    HubProperty,
    HubPropertyOperation,
)
from lego_r2d2.protocol.messages import (
    MsgHubAlert,
    MsgHubProperties,
    MsgPortInfo,
    MsgPortModeInfo,
    MsgPortValueCombined,
)


class TestHubPropertiesDecode:
    def test_decode_fw_version(self) -> None:
        payload = bytes([
            int(HubProperty.FW_VERSION),
            int(HubPropertyOperation.UPDATE),
            0x01, 0x02, 0x03, 0x04,
        ])
        msg = MsgHubProperties.decode(payload)
        assert msg.prop == HubProperty.FW_VERSION
        assert msg.operation == HubPropertyOperation.UPDATE
        assert msg.value == bytes([0x01, 0x02, 0x03, 0x04])

    def test_decode_button(self) -> None:
        payload = bytes([
            int(HubProperty.BUTTON),
            int(HubPropertyOperation.UPDATE),
            0x01,  # pressed
        ])
        msg = MsgHubProperties.decode(payload)
        assert msg.prop == HubProperty.BUTTON
        assert msg.value == bytes([0x01])

    def test_decode_battery(self) -> None:
        payload = bytes([
            int(HubProperty.BATTERY_VOLTAGE_PERCENT),
            int(HubPropertyOperation.UPDATE),
            0x50,  # 80%
        ])
        msg = MsgHubProperties.decode(payload)
        assert msg.prop == HubProperty.BATTERY_VOLTAGE_PERCENT
        assert msg.value == bytes([0x50])


class TestHubAlertDecode:
    def test_decode_low_voltage_alert(self) -> None:
        payload = bytes([
            int(AlertType.LOW_VOLTAGE),
            int(AlertOperation.UPDATE),
            int(AlertPayload.ALERT),
        ])
        msg = MsgHubAlert.decode(payload)
        assert msg.alert_type == AlertType.LOW_VOLTAGE
        assert msg.payload_val == AlertPayload.ALERT

    def test_decode_ok(self) -> None:
        payload = bytes([
            int(AlertType.HIGH_CURRENT),
            int(AlertOperation.UPDATE),
            int(AlertPayload.OK),
        ])
        msg = MsgHubAlert.decode(payload)
        assert msg.alert_type == AlertType.HIGH_CURRENT
        assert msg.payload_val == AlertPayload.OK


class TestPortInfoDecode:
    def test_decode_mode_info(self) -> None:
        # PortInfoType.MODE_INFO = 0x01
        payload = bytes([
            0x00,  # port A
            0x01,  # MODE_INFO
            0x0F,  # capabilities
            0x04,  # mode_count = 4
            0x07, 0x00,  # input_modes bitmask
            0x07, 0x00,  # output_modes bitmask
        ])
        msg = MsgPortInfo.decode(payload)
        assert msg.port == 0x00
        assert msg.mode_count == 4
        assert msg.input_modes == 0x0007
        assert msg.output_modes == 0x0007

    def test_decode_port_value(self) -> None:
        payload = bytes([0x02, 0x00, 0x42, 0x00])
        msg = MsgPortInfo.decode(payload)
        assert msg.port == 0x02
        assert msg.data == bytes([0x42, 0x00])


class TestPortModeInfoDecode:
    def test_decode_name(self) -> None:
        # PortModeInfoType.NAME = 0x00
        payload = bytes([
            0x00,  # port
            0x02,  # mode
            0x00,  # NAME
        ]) + b"ANGLE\x00"
        msg = MsgPortModeInfo.decode(payload)
        assert msg.port == 0x00
        assert msg.mode == 0x02
        assert msg.name == "ANGLE"

    def test_decode_raw(self) -> None:
        payload = bytes([0x00, 0x00, 0x01]) + struct.pack("<ff", 0.0, 100.0)
        msg = MsgPortModeInfo.decode(payload)
        assert msg.port == 0x00
        assert msg.mode == 0x00
        assert len(msg.data) == 8


class TestPortValueCombinedDecode:
    def test_decode(self) -> None:
        payload = bytes([
            0x00,  # port
            0x06, 0x00,  # mode_mask
            0x01, 0x02, 0x03, 0x04,
        ])
        msg = MsgPortValueCombined.decode(payload)
        assert msg.port == 0x00
        assert msg.mode_mask == 0x0006
        assert msg.values == bytes([0x01, 0x02, 0x03, 0x04])
