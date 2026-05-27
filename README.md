# PulseMaster - Embedded Heart Rate and HRV Monitor

PulseMaster is a first-year embedded systems prototype built with a Raspberry Pi Pico W, a CrowTail Pulse Sensor v2.0, an OLED display and a rotary encoder. The device reads analog pulse-sensor data, estimates heart rate and calculates basic HRV metrics directly on the Pico.

The project was built as a hands-on hardware prototype. The main focus was sensor reading, signal peak detection, user interaction through a small device interface and presenting measurement results on the OLED display.

## Features

- Raspberry Pi Pico W MicroPython application.
- CrowTail Pulse Sensor v2.0 analog signal sampling.
- 250 Hz ADC sampling using a PIO-based timer.
- OLED menu with two modes: heart-rate measurement and HRV analysis.
- Rotary encoder navigation and push-button selection.
- Heart-rate estimate from pulse-to-pulse interval data.
- HRV metrics: mean PPI, mean HR, SDNN and RMSSD.
- PWM LED feedback when pulse peaks are detected.

## Hardware

- Raspberry Pi Pico W
- CrowTail Pulse Sensor v2.0
- SSD1306-based 128x64 OLED display
- Rotary encoder with push button
- LED connected through PWM

## Pin Mapping

| Function | Pico GPIO |
| --- | --- |
| Pulse sensor ADC | GPIO 26 / ADC0 |
| OLED SCL | GPIO 15 |
| OLED SDA | GPIO 14 |
| Rotary encoder push | GPIO 12 |
| Rotary encoder A | GPIO 10 |
| Rotary encoder B | GPIO 11 |
| PWM LED | GPIO 21 |

## Repository Structure

```text
src/main.py  Main MicroPython application for the Pico
```

## Required Pico Libraries

The code expects the following helper modules to be available on the Pico:

- `fifo`
- `piotimer`
- `ssd1306`

In the original course setup, these were installed to the Pico `/lib` directory from the Metropolia Pico helper library package. The application code in this repository is the project-specific PulseMaster code.

## Running On Pico

1. Flash MicroPython to the Raspberry Pi Pico W.
2. Copy the required helper modules to the Pico `/lib` directory.
3. Copy `src/main.py` to the Pico as `main.py`.
4. Connect the hardware according to the pin mapping above.
5. Reset the Pico and use the rotary encoder to select a measurement mode.

## Notes

This was a prototype-level embedded project. The measurement quality depends heavily on sensor placement, signal strength and movement noise. The project demonstrates practical embedded programming, sensor integration and basic signal-processing logic rather than medical-grade measurement accuracy.
