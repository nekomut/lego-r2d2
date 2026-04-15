# Devices API Reference

## Device (base)

::: lego_r2d2.devices.base.Device
    options:
      members:
        - subscribe
        - unsubscribe
        - stream
        - values
        - handle_port_value

## Motor

::: lego_r2d2.devices.motor.Motor
    options:
      members:
        - run_forever
        - run_time
        - stop

## EncodedMotor

::: lego_r2d2.devices.motor.EncodedMotor
    options:
      members:
        - run_forever
        - run_time
        - run_angle
        - run_target
        - preset_encoder
        - stop

## PairedMotor

::: lego_r2d2.devices.motor.PairedMotor
    options:
      members:
        - run_forever
        - run_time
        - run_angle
        - run_target
        - stop

## LEDRGB

::: lego_r2d2.devices.led.LEDRGB
    options:
      members:
        - set_color
        - set_rgb
        - off

## TiltSensor

::: lego_r2d2.devices.sensor.TiltSensor

## VisionSensor

::: lego_r2d2.devices.sensor.VisionSensor

## VoltageSensor

::: lego_r2d2.devices.power.VoltageSensor

## CurrentSensor

::: lego_r2d2.devices.power.CurrentSensor

## R2D2

::: lego_r2d2.droids.r2d2.R2D2
    options:
      members:
        - connect
        - disconnect
        - hub
        - walk_forward
        - walk_backward
        - walk_stop
        - turn_left
        - turn_right
        - turn_head
        - look_left
        - look_right
        - look_center
        - set_led_color
        - set_led_rgb
        - get_tilt
