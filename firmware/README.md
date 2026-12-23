# NOVA firmware

This Arduino-ESP32 project targets an ESP32-S3-WROOM-1 N8 using PlatformIO's matching 8 MB DevKitC-1 profile. GPIO assignments in [pins.h](include/pins.h) are candidates. No physical board has been programmed.

See [validation and measured build sizes](VALIDATION.md) for reproducible checks and limitations.

## Build and inspect

From this directory, use an existing installation of Python 3.11+, PlatformIO, the pinned Espressif32 platform and a C++11 host compiler. The build uses the platform's own Arduino framework and Wire, with no extra sensor or graphics libraries. If dependencies are missing, obtain approval before installing them.

```powershell
python test/run.py
pio run -e nova
pio run -e wokwi
python ../hardware/simulation/check.py
```

The first command rebuilds the portable tests under `.pio` and writes [ten real C++ eye renders](test/frames.svg). It finds g++ on PATH or the local MSYS2 UCRT installation. Set CXX to the full path of another GNU-compatible compiler if needed. PlatformIO regenerates [behavior.h](include/behavior.h) from [behavior.json](behavior.json) with the pre-build script. Change the JSON, regenerate the simulator data as described in the project README and rerun the tests. No generated binary should be used as a source file.

- **nova** uses native USB Serial/JTAG CDC. The [DevKitC-1 profile](https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32s3/esp32-s3-devkitc-1/user_guide_v1.1.html) supplies the SoC and flash settings. None of the DevKit's on-board peripherals are required.
- **wokwi** selects UART0 for logging and replaces the touch electrode and climate sensor with [virtual controls](../hardware/simulation/README.md). Use this target only with the simulation.

## Behavior and timing

The machine uses elapsed unsigned milliseconds, including across the system timer wrap. It ignores changes shorter than 35 ms. A first confirmed press enters HAPPY, a second enters EXCITED, and at least three in a sliding 1.5 s window enter ANGRY. Holding for 1.2 s enters SLEEPING. After release, another press wakes NOVA. A shock can also wake it. Three distinct crossings of 1.8 g within a second yield DIZZY. A lone crossing of 1.4 g yields SURPRISED. Filtered horizontal tilt beyond 0.35 g triggers CURIOUS once per direction change and continuously steers gaze. The IMU is mounted on the back. Verify gaze polarity on the bench.

After timed reactions, temperature or humidity outside the configured range selects SAD. Inactivity takes priority at 45 s (SLEEPY) and 90 s (SLEEPING). The sleep expression reduces the display update target to 5 Hz and dims LEDs. It leaves the MCU awake to detect movement and touch. This is behavioral sleep, with no deep-sleep power claim.

[Machine](include/machine.h) handles the gesture windows, hysteresis and low-pass filter. [Face](include/face.h) rasterizes independent eyes into one 1,024-byte page buffer. A gliding eye pose, blink offset, animated spiral, hollow surprise pupil and glint recreate the supplied expression sheet. The hardware driver sends up to 64 pixel bytes per service pass, so the renderer can wait for the preceding frame before reusing that single buffer. The nominal awake rate is 25 frames/s. Wire calls remain synchronous with a 12 ms transaction timeout. RMT sends both GRB pixels asynchronously. Physical RGB codes are divided by eight for brightness and power margin. LEDC plays two-note cues. The piezo's resonance and enclosure can strongly affect the audible result. Tune on hardware.

## Electrical integration

- GPIO8/9 drive SDA/SCL at a target 400 kHz. Check bus capacitance, pull-ups and rise time before relying on this rate. The [SSD1306](https://cdn-shop.adafruit.com/datasheets/SSD1306.pdf) module at 0x3C needs its own reset provision and the expected 128 × 64 glass orientation.
- The [MPU-6050 register map](https://www.sigmaelectronica.net/wp-content/uploads/2025/08/MPU-6000.pdf) defines the 14-byte burst starting at 0x3B. Read acceleration at ±4 g and Z rotation at ±250 °/s every 20 ms. Only acceleration drives reactions. Z rotation is diagnostic.
- The driver decodes signed calibration trims and applies the [BME280 compensation method](https://www.bosch-sensortec.com/media/boschsensortec/downloads/datasheets/bst-bme280-ds002.pdf) for temperature and humidity at 0x76. Pressure is disabled. Samples are low-pass filtered at nominal 2 Hz.
- Keep the top electrode untouched for at least one second after power-up. The first 80 nonzero readings form the initial baseline. [ESP32-S3 touch counts rise with contact](https://docs.espressif.com/projects/arduino-esp32/en/latest/api/touch.html). Tune the initial 18% threshold in the driver against the final dielectric. A zero sample is ignored as a contact.
- GPIO16 drives the two pixels through the board's level translator. GPIO17 controls the piezo. Do not infer drive compatibility from the Wokwi drawing. The [RMT driver](https://docs.espressif.com/projects/esp-idf/en/v4.4.7/esp32s3/api-reference/peripherals/rmt.html) uses the API shipped with the selected framework.

## Bring-up and recovery

Only after explicit test approval, confirmation that rover wheels are raised and motors unplugged, and identification of the isolated ESP32-S3 port, use the **nova** profile. Hold BOOT, pulse RESET, release BOOT, then run `pio run -e nova -t upload --upload-port <verified-port>` with the actual verified port. Reset and check for a newly enumerated USB CDC device. Use `pio device monitor -p <verified-port> -b 115200` on that device. Do not use a guessed COM number.

Look for the state line and one diagnostic report per second. A zero in oled, imu, env or led indicates a failed or pending device. Disregard the previous readings whenever their validity flag is zero. Absent I²C devices are retried every three seconds. Unplugged or misidentified sensors drop out of decisions. A hard short on the bus can affect every device and requires physical recovery. Check touch baseline, each gaze direction, sensor scaling, color order, sound and USB resets. Measurements, EMI, acoustic performance, touch noise, sensor accuracy, orientation and real frame timing remain unverified.
