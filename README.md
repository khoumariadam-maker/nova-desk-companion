# NOVA: an ESP32-S3 desktop companion (design and simulation)

NOVA is a small desktop companion that shows one of ten moods on a 128 x 64 OLED, two RGB "cheeks" and short piezo sounds. It reacts to touch, motion, temperature and humidity.

This repository holds the **design work**: a KiCad schematic and 2-layer PCB, ESP32-S3 firmware, an offline browser simulator, a 3D-printable enclosure and the scripts and tests that check them.

> **Status: engineering draft. No physical NOVA board was built, powered or programmed.** Everything below was checked only in software (ERC/DRC, builds, host tests, browser tests, a simulated reset transient). See [PROJECT_STATUS.md](PROJECT_STATUS.md) for the PASS / UNVERIFIED / SIMULATED matrix. Do not send the fabrication files to a manufacturer without review.

![Simulator](docs/1440x900.png)

## What it does

- Ten expressions (happy, excited, angry, sleeping, dizzy, surprised, curious, ...) driven by a timed state machine: taps, a long hold, shake, tilt and out-of-range temperature or humidity each trigger a reaction.
- The same behaviour is implemented twice, in C++ (firmware) and JavaScript (simulator). A test compares 50 samples across ten emotions.
- **V2 "Awakening" (in progress):** a larger studio with a seeded personality model, a pan/tilt enclosure concept, a serial protocol and a small gesture model. See [docs/v2](docs/v2). Only software behaviour is tested ([docs/v2/CORE_TESTS.md](docs/v2/CORE_TESTS.md)); hardware, power draw and sensor performance are unverified.

## Try it

Open `simulator/index.html` in a browser. No server or installation needed. Tap the device once, twice, three times; try shake, tilt and hold; search the BOM and explore the PCB in the other views.

## Hardware

| Part | Role |
|---|---|
| ESP32-S3-WROOM-1-N8 (U1) | MCU, native USB on GPIO19/20 |
| LDL1117-3.3 (U2) | 3.3 V regulator |
| USBLC6-2SC6 (U3) | USB ESD protection |
| MPU-6050 (U4) | 6-axis IMU (I2C) |
| BME280 (U5) | temperature / humidity (I2C) |
| SN74AHCT1G125 (U6) | 3.3 V to 5 V buffer for the pixel data line |
| SSD1306 128x64 module (J2) | OLED (I2C 0x3C) |
| 2x WS2812B | RGB cheeks |
| Passive piezo PKMCS0909E4000-R1 | sound |
| USB-C receptacle, PTC fuse, reset/boot buttons, passives | see the full list |

Full list with footprints and datasheet links: [hardware/bom/NOVA.csv](hardware/bom/NOVA.csv). Pin candidates: I2C on GPIO8/9, touch sense GPIO4, pixels GPIO16, piezo GPIO17 (all still **candidates**, see [firmware/include/pins.h](firmware/include/pins.h)). Board: 60 x 60 mm, two copper layers.

### Diagrams

- System: [docs/system.svg](docs/system.svg) and [docs/functions.svg](docs/functions.svg)
- Schematic: [hardware/previews/NOVA.pdf](hardware/previews/NOVA.pdf)
- PCB renders: [top](hardware/previews/pcb-A-top.png), [bottom](hardware/previews/pcb-A-bottom.png)
- Enclosure: [mechanical/exploded.svg](mechanical/exploded.svg)

## Repository layout

| Folder | Content |
|---|---|
| `firmware/` | PlatformIO / Arduino-ESP32 firmware and host tests |
| `hardware/` | KiCad project, BOM, datasheet links, previews, draft Gerbers, Wokwi / SPICE files, `v2/` |
| `mechanical/` | OpenSCAD model and STL / STEP meshes of the enclosure |
| `simulator/`, `studio/` | offline browser simulator (V1) and studio (V2) |
| `scripts/`, `tests/` | generators and checks (they overwrite their outputs) |
| `ml/` | small gesture model trained on **synthetic** IMU windows |
| `docs/` | electrical notes, review reports, screenshots, dev journal |

## Build and test

Tools used: Python 3.11+, Node 20, PlatformIO, KiCad 10 (its bundled Python), a C++ compiler for host tests.

```powershell
python scripts/sync.py
python firmware/test/run.py
node tests/compare.cjs
python tests/ui.py
cd firmware
pio run -e nova -e wokwi
python ../hardware/simulation/check.py
```

More detail, bring-up gates and the safety sequence before powering a real board are in [README_DETAILED.md](README_DETAILED.md) and [firmware/README.md](firmware/README.md).

## How it was made

The development journal ([docs/journal](docs/journal)) records that the work was done with AI coding agents (Codex) for the circuit, board and firmware, with the project owner directing it. <!-- TODO (owner): describe exactly which parts you designed, reviewed or changed yourself. -->

## What I learned

TODO (owner): write your own lessons. Documented from the files: the checks repeatedly found real issues (ground islands, package clearances, rapid-tap timing, a missing function in the motion module), and "ERC/DRC clean" is not the same as "works on the bench".

## Known limits

Release blockers listed in [PROJECT_STATUS.md](PROJECT_STATUS.md): USB current and inrush, pixel voltage ceiling, USB impedance, RF antenna clearance, thermals, footprints versus real parts, and enclosure fit are all unverified.

## License

TODO (owner): choose a license. No license is declared yet.
