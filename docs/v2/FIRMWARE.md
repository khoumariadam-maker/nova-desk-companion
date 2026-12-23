# Awakening firmware · integration record · 20 December 2026

The new [PlatformIO profile](../../firmware/platformio.ini) targets a candidate ESP32-S3-WROOM-1-N16R8. The existing `nova` and `wokwi` profiles retain the ten-state Rev A firmware. All GPIOs remain [candidates](../../firmware/include/pins.h). No board was opened, flashed or driven.

## Reproduce locally

From NOVA, with the cached toolchain and Python, NumPy, Node and g++ available, run

```powershell
python ml/verify.py
Set-Location firmware
pio run -e awakening -e nova -e wokwi -j 4
python ../hardware/simulation/check.py
```

The app reuses the V1 SSD1306 framebuffer, compensated BME280 readings, MPU-6050 bursts, touch filtering, LED current limits and input state machine. [Awakening](../../firmware/src/awakening.cpp) adds [USB telemetry and controls](PROTOCOL.md), [IMU inference](TINYML.md) and an optional session-only greeting habit. Audio starts muted. Learning starts off. When enabled, the eighth and every fourth subsequent confirmed tap after a pause longer than six seconds can upgrade HAPPY to EXCITED. The actual condition uses the interval since the preceding confirmed press. Hold, agitation and sleep still supersede that state. Counts saturate at 65,535 and clear on opt-out or restart. Device history stays in RAM. The richer persistent personality, face editor, vision, head motion and power model remain Studio features.

At each pass the parser consumes up to 40 bytes. Input processing runs nominally every 10 ms with an additional IMU deadline check. A valid new burst feeds one sample every ≥20 ms. I²C activity, USB backpressure and cooperative task scheduling may introduce jitter. A gap over 30 ms invalidates the classifier window. Display updates request 25 Hz awake and 5 Hz asleep. This is behavioral sleep with the CPU awake. No actuator pin initialization, PWM servo commands, camera, microphone, wireless services or OTA writer are present. There is no calibrated physical emergency stop. Keep motors disconnected.

## Build evidence

PlatformIO Espressif32 7.0.1, Arduino framework 3.20017.241212+sha.dcc1105b, Xtensa 8.4.0+2021r2-patch5. The build used the existing package cache with permission to create the PlatformIO lock. No package installation or upload. Selected lines from the three-target run, exit 0, in build order

```text
RAM:   [=         ]   6.4% (used 20820 bytes from 327680 bytes)
Flash: [=         ]   9.1% (used 303077 bytes from 3342336 bytes)
RAM:   [=         ]   6.6% (used 21600 bytes from 327680 bytes)
Flash: [          ]   4.7% (used 310057 bytes from 6553600 bytes)
  "$PYTHONEXE" "$OBJCOPY" --chip esp32s3 elf2image --flash_mode ${__get_board_flash_mode(__env__)} --flash_freq ${__get_board_f_image(__env__)} --flash_size 16MB --elf-sha256-offset 0xb0 -o $TARGET $SOURCES
RAM:   [=         ]   6.3% (used 20748 bytes from 327680 bytes)
Flash: [=         ]   9.4% (used 315505 bytes from 3342336 bytes)
nova           SUCCESS   00:01:59.172
awakening      SUCCESS   00:02:09.133
wokwi          SUCCESS   00:01:48.947
========================= 3 succeeded in 00:05:57.253 =========================
```

The stock DevKitC-1 banner still identifies its N8 base. The override selects QIO flash, OPI PSRAM SDK settings, BOARD_HAS_PSRAM, a 16 MB image and default_16MB partitions with two 0x640000 application slots. [Espressif's variant table](https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32s3/esp32-s3-devkitc-1/user_guide_v1.1.html) defines the intended N16R8 memory combination. The compiled classifier allocates no PSRAM. Confirm actual flash ID, PSRAM detection, partitions, bootloader and heap on the intended board before integration. Neither boot nor external memory function is established by compilation.

Application SHA-256 from Get-FileHash on the Awakening binary from this run

```text
F034A3E96DB1DE25D66B4501F835D8D053987BD63D063D35FC2A7E496C700B13
```

Versus V1, linked usage increased by 780 bytes static RAM and 6,980 bytes flash for the whole target, including driver configuration. These differences cannot isolate the classifier. The V1 static wiring checker still found 9 parts, 27 links, matching connectivity and valid Wokwi ELF and application signatures. Wokwi execution remains unverified.

## Hold points

The [portable tests](../../firmware/test/awakening.cpp) check that candidate GPIO numbers are unique and exclude straps, native USB and GPIO26–37. The [S3 pin guidance](https://docs.espressif.com/projects/esp-idf/en/v4.4.2/esp32s3/api-reference/peripherals/gpio.html) explains flash and PSRAM reservations. Check the actual module, especially devices sharing GPIO38 or 48, and external JTAG use on GPIO39–42. Verify all peripheral identities, orientation, grounds, power integrity, USB current contract, touch thresholds, sample timing and display behavior separately. The pin list records planned expansion options. It does not certify wiring. Follow the [project bring-up gates](../../README.md) before any separately authorized physical test.
