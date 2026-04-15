# Protocol API Reference

## Message Base Classes

::: lego_r2d2.protocol.messages.Message
    options:
      members:
        - encode

::: lego_r2d2.protocol.messages.DownstreamMessage

::: lego_r2d2.protocol.messages.UpstreamMessage
    options:
      members:
        - decode

## Downstream Messages (PC -> Hub)

::: lego_r2d2.protocol.messages.MsgHubPropertiesRequest

::: lego_r2d2.protocol.messages.MsgHubActionRequest

::: lego_r2d2.protocol.messages.MsgHubAlertRequest

::: lego_r2d2.protocol.messages.MsgPortInfoRequest

::: lego_r2d2.protocol.messages.MsgPortModeInfoRequest

::: lego_r2d2.protocol.messages.MsgPortInputFmtSetupSingle

::: lego_r2d2.protocol.messages.MsgPortOutput

::: lego_r2d2.protocol.messages.MsgVirtualPortSetup

## Upstream Messages (Hub -> PC)

::: lego_r2d2.protocol.messages.MsgHubProperties

::: lego_r2d2.protocol.messages.MsgHubActionResponse

::: lego_r2d2.protocol.messages.MsgHubAlert

::: lego_r2d2.protocol.messages.MsgHubAttachedIO

::: lego_r2d2.protocol.messages.MsgGenericError

::: lego_r2d2.protocol.messages.MsgPortInfo

::: lego_r2d2.protocol.messages.MsgPortModeInfo

::: lego_r2d2.protocol.messages.MsgPortValueSingle

::: lego_r2d2.protocol.messages.MsgPortValueCombined

::: lego_r2d2.protocol.messages.MsgPortInputFmtSingle

::: lego_r2d2.protocol.messages.MsgPortInputFmtCombined

::: lego_r2d2.protocol.messages.MsgPortOutputFeedback

## Codec

::: lego_r2d2.protocol.codec.parse_message

## Constants

::: lego_r2d2.protocol.consts.MessageType

::: lego_r2d2.protocol.consts.DeviceType

::: lego_r2d2.protocol.consts.PortID

::: lego_r2d2.protocol.consts.Color

::: lego_r2d2.protocol.consts.HubProperty

::: lego_r2d2.protocol.consts.HubAction

::: lego_r2d2.protocol.consts.MotorEndState

::: lego_r2d2.protocol.consts.PortOutputSubCommand
