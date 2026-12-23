# Wokwi target

This directory models selected peripherals for embedded code testing. The browser app is a separate behavioral simulation. Neither simulator establishes USB integrity, regulator stability, ESD protection, safe currents, signal levels, touch sensitivity or assembly fit.

## Start

1. From `NOVA/firmware`, run `pio run -e wokwi` and `python ../hardware/simulation/check.py`.
2. Open **NOVA/hardware/simulation** as the VS Code workspace. Its [configuration](wokwi.toml) points to the sibling build using paths relative to this file. The sibling output directory must remain accessible.
3. With an active Wokwi extension license, invoke **Wokwi: Start Simulator**. The [PlatformIO integration](https://docs.wokwi.com/vscode/platformio) accepts the application binary and ELF. The app uses no filesystem or OTA partitions. Wokwi supplies its bootloader, and the diagram requests 8 MB flash.
4. Tap **T**, double-tap, triple-tap, hold for 1.2 s, release, then tap to wake. Move the top potentiometer for temperature (0–45 °C) or lower knob for humidity (0–100%). Select the motion sensor and adjust X to ±0.7 g. Set Z above 1.4 g to trigger surprise. Repeated peaks above 1.8 g must drop below that level between peaks to count. The UART serial monitor should report the current mood and sensor status.

## Support and substitutions

The [ESP32 simulator](https://docs.wokwi.com/guides/esp32) lists the S3 DevKitC-1 and supports master I²C, RMT, LEDC and ADC. This model uses the following documented parts.

| Virtual part | Mapping |
| --- | --- |
| [SSD1306](https://docs.wokwi.com/parts/board-ssd1306) | 0x3C, SDA GPIO8, SCL GPIO9 |
| [MPU6050](https://docs.wokwi.com/parts/wokwi-mpu6050) | Same I²C bus, AD0 low for 0x68 |
| Two [NeoPixels](https://docs.wokwi.com/parts/wokwi-neopixel) | GPIO16 to the left DIN, then left DOUT to right DIN |
| [Buzzer](https://docs.wokwi.com/parts/wokwi-buzzer) | GPIO17, low virtual volume |
| [Button](https://docs.wokwi.com/parts/wokwi-pushbutton) | GPIO4 with pull-up replaces capacitive touch. Electrode physics are outside this model. |
| Two [potentiometers](https://docs.wokwi.com/parts/wokwi-potentiometer) | Simulation-only GPIO1 and GPIO2 inject climate values because a native BME280 model was not found in the parts reference. They bypass calibration and I²C. |

UART0 replaces USB CDC. Level translation, protection, bypassing, bias networks, buzzer impedance, antenna and power circuitry are omitted from the virtual wires. Always use the schematic for physical work.

[check.py](check.py) checks candidate GPIOs against the [module pin definitions](https://documentation.espressif.com/esp32-s3-wroom-1_wroom-1u_datasheet_en.pdf) and the board manifest, I²C address straps, virtual wiring and build artifact signatures. It cannot confirm Wokwi runtime behavior. The local extension was identified but no authenticated simulator session was started. No external upload was made.
