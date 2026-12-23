# Embedded validation • 19–20 December 2026

All commands here run from `NOVA/firmware`. Local builds only. No installation, serial connection or flash attempt. Build artifacts are in ignored `.pio` subdirectories and can be regenerated.

| Check | Outcome | Evidence |
| --- | --- | --- |
| C++ host execution | PASS | `python test/run.py` with MSYS2 UCRT g++ 16.2.0 and C++11 produced [ten captured frames](test/frames.svg). The test executable passed again via `.\.pio\host.exe`. |
| GPIO and bus mapping | PASS | `python ../hardware/simulation/check.py` compared the module's pad map, address straps, OLED bus pins and the virtual wires to the project sources. |
| ESP32-S3 application builds | PASS | `pio run -e nova -e wokwi -j 4` returned two successes. After improving the rasterizer and RTOS yield, `pio run -e nova -j 2` refreshed the earlier target. The Wokwi compile already included both changes. |
| Wokwi files | PASS | The checker read both configured build paths and verified their ESP image and ELF magic bytes. |
| Wokwi execution | UNVERIFIED | VS Code extension discovered, no standalone CLI on PATH. No authenticated simulation was launched. |
| Physical operation | UNVERIFIED | No pin, USB, output, input or timing measurement was taken. |

## Final linked sizes

The 20 December incremental verification used `pio run -e nova -e wokwi -j 4` and returned exit code 0. PlatformIO reports static RAM and application partition usage. Dynamic heap, stack depth and frame rate need measurement on a running target.

```text
Processing nova (platform: platformio/espressif32@7.0.1; board: esp32-s3-devkitc-1; framework: arduino)
PLATFORM: Espressif 32 (7.0.1) > Espressif ESP32-S3-DevKitC-1-N8 (8 MB QD, No PSRAM)
 - framework-arduinoespressif32 @ 3.20017.241212+sha.dcc1105b 
 - toolchain-xtensa-esp32s3 @ 8.4.0+2021r2-patch5
RAM:   [=         ]   6.4% (used 20820 bytes from 327680 bytes)
Flash: [=         ]   9.1% (used 303077 bytes from 3342336 bytes)
========================= [SUCCESS] Took 42.82 seconds =========================
Processing wokwi (platform: platformio/espressif32@7.0.1; board: esp32-s3-devkitc-1; framework: arduino)
PLATFORM: Espressif 32 (7.0.1) > Espressif ESP32-S3-DevKitC-1-N8 (8 MB QD, No PSRAM)
 - framework-arduinoespressif32 @ 3.20017.241212+sha.dcc1105b 
 - toolchain-xtensa-esp32s3 @ 8.4.0+2021r2-patch5
RAM:   [=         ]   6.3% (used 20748 bytes from 327680 bytes)
Flash: [=         ]   9.4% (used 315505 bytes from 3342336 bytes)
========================= [SUCCESS] Took 32.99 seconds =========================
nova           SUCCESS   00:00:42.817
wokwi          SUCCESS   00:00:32.987
========================= 2 succeeded in 00:01:15.803 =========================
```

## Test output

The following output comes from the host executable, the Wokwi checker and `Get-FileHash .pio/build/nova/firmware.bin,.pio/build/wokwi/firmware.bin | Format-List Hash,Path`. The two application files measured 303,440 and 315,872 bytes respectively. File length includes image overhead and differs from linked flash use.

```text
PASS touch debounce, tap count, hold, wake, expiry, repeat reset
PASS temperature, humidity, fault recovery, inactivity and millis wrap
PASS tilt, shock, distinct shake peaks, IMU loss and expiry
PASS BME280 signed trim decoding, synthetic compensation and skipped data
PASS ten unique nonempty eye frames, blink and motion. Face memory 1108 bytes
PASS firmware GPIO, native USB and I2C manifest checks
PASS static wiring, 9 parts, 27 connections, pins.h correspondence
PASS firmware path and signature, 315872 bytes
PASS elf path and signature, 8100020 bytes


Hash : B4D2ABDDC1157B28E22F364F1B7E7B0208BD973EAC835405E0C119AC4DB9DAAB
Path : D:\car-rover\NOVATEST\NOVA\firmware\.pio\build\nova\firmware.bin

Hash : 9388CCD31E178B1BFEF36A138EF16BAE98D4E43D6D95C8664C2CC93E7C6F3C65
Path : D:\car-rover\NOVATEST\NOVA\firmware\.pio\build\wokwi\firmware.bin
```

## Problems encountered

- The first PlatformIO invocation could not lock the user's package directory inside the sandbox. The same build with access to the existing lockfile succeeded.
- The initial host runner used a relative executable path that Windows could not launch. It now resolves the absolute path. A later relink briefly failed with permission denied on an existing test binary. The executable was subsequently verified directly with all assertions active.
- An early checker run reported a missing Wokwi binary while that target was still building. The complete checker passed after compilation.
- Early face rasterization showed gaps in the angry expression and weak spiral contrast. Inverse mapping and an adjusted spiral mask fixed the sampled frames.

The tests cover state transitions and software render output. The synthetic climate test checks signed trim packing and a controlled compensation example. It gives no evidence of real sensor accuracy. The Wokwi checker is a static project check and does not establish runtime or electrical compatibility.
