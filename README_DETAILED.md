# NOVA • interactive desktop companion

[Open the simulator](simulator/index.html) · [Project status and validation](PROJECT_STATUS.md) · [Environment](ENVIRONMENT_REPORT.md) · [Hardware drawings](hardware/previews/) · [Firmware](firmware/README.md) · [Enclosure](mechanical/README.md)

NOVA uses a 128 × 64 OLED, two RGB cheeks and short sounds to express ten moods in response to touch, motion, temperature and humidity. This is an ESP32-S3 bench design with an offline browser prototype. Everything here is separate from the rover. **Rev A remains an engineering draft. Hold fabrication and USB host testing pending the checks below.**

![Interactive device lab](docs/1440x900.png)

## Try it in a minute

Double-click `simulator/index.html`. No server or installation is required. From the NOVA directory in PowerShell you can also run `Start-Process .\simulator\index.html`.

1. Tap the device once, twice, then three times within 1.5 seconds. Try Shake, Tilt and Hold. A new tap wakes it. Use the speaker icon for sound and the top-right arrow to reset.
2. Move temperature above 30 °C or humidity below 25%. Let any timed reaction finish. Toggle sensor failure to check fallback. Use **Sensors** to send a single bump, and **State machine** to preview each destination.
3. Search **BOM** for BME280 and select U5. In **PCB explorer**, select SDA, flip the board, toggle layers and use the wheel or zoom buttons. Open **Schematic** for the original KiCad vector drawing.

The [simulator guide](simulator/README.md) explains manual overrides, event history, timeouts and approximations. The JS renderer is inspired by the original expression sheet in the parent workspace. [These ten frames](firmware/test/frames.svg) come directly from the C++ OLED buffer.

## Inspect the electronics

Open [NOVA.kicad_pro](hardware/kicad/NOVA.kicad_pro) in KiCad 10, then the [schematic](hardware/kicad/NOVA.kicad_sch) or [PCB](hardware/kicad/NOVA.kicad_pcb). Keep the symbol and footprint tables next to the project. Use the Appearance panel for individual layers, highlight nets and open the 3D viewer with Alt+3. The actual board is 60 × 60 mm with two copper layers. The ESP32-S3-WROOM-1-N8 antenna projects beyond the left edge. U1 uses native USB on GPIO19/20. The 3.3 V I²C bus on GPIO8/9 serves the SSD1306, MPU-6050 and BME280. GPIO4 senses touch, GPIO16 drives the level-shifted pixels and GPIO17 drives the passive piezo.

| Inspect | Files |
|---|---|
| Architecture and calculations | [System](docs/system.svg), [functional diagram](docs/functions.svg), [pin map, addresses, power and margins](docs/ELECTRICAL.md), [manufacturer references](hardware/datasheets/README.md) |
| Schematic | [PDF](hardware/previews/NOVA.pdf), [SVG](hardware/previews/NOVA.svg), [netlist](hardware/previews/NOVA.net), [ERC](hardware/previews/ERC.rpt), [checks](docs/SCHEMATIC_CHECKS.md) |
| Parts | [CSV](hardware/bom/NOVA.csv), [pin and net manifest](hardware/bom/parts.json). 56 references include 12 board-only features |
| Board | [Layout review and rebuild commands](docs/PCB.md), [front](hardware/previews/pcb-front.svg), [back](hardware/previews/pcb-back.svg), [top copper](hardware/previews/pcb-front-copper.svg), [bottom copper](hardware/previews/pcb-back-copper.svg) |
| Assembly | [Front](hardware/previews/pcb-front-assembly.svg), [back](hardware/previews/pcb-back-assembly.svg), [previews directory](hardware/previews/) |
| Native 3D renders | [Top](hardware/previews/pcb-A-top.png) and [bottom](hardware/previews/pcb-A-bottom.png). These show the carrier with its header. The OLED daughterboard is illustrated separately in the exploded assembly |
| Board checks | [Latest DRC](docs/review-drc.txt), [verified inputs](docs/review-inputs.txt), [pad audit](docs/pcb-audit.txt), [plot validation](docs/pcb-plots.txt) |
| Fabrication draft | [Gerbers, drill and placement files](hardware/manufacturing/DRAFT/). Inspect with a Gerber viewer and compare drills, paste and masks before any release |
| Mechanical | [Assembly drawing](mechanical/exploded.svg), [model](mechanical/NOVA.scad), [tray](mechanical/tray.stl), [bezel](mechanical/bezel.stl), [cradle](mechanical/cradle.stl), [dimensions and assembly](mechanical/README.md) |

The generators in scripts/ overwrite their corresponding outputs. Preserve manual edits before regenerating. See the individual verification records for commands.

## Build and test

From NOVA, with the [surveyed tools](ENVIRONMENT_REPORT.md) and cached dependencies available, run the following. PlatformIO can fetch missing packages on a fresh system. Obtain approval first if installation is needed.

```powershell
python scripts/sync.py
python firmware/test/run.py
node tests/compare.cjs
python tests/ui.py
Set-Location firmware
pio run -e nova -e wokwi -j 4
python ../hardware/simulation/check.py
Set-Location ..
```

The [firmware guide](firmware/README.md) covers wiring, sensor failure handling, timing, the Arduino framework and USB recovery. [Wokwi instructions and substitutions](hardware/simulation/README.md) use the separate virtual build, button and two analog knobs. To repeat the idealized reset analysis on this PC run `D:/KiCad/bin/python.exe scripts/spice.py`. The [netlist](hardware/simulation/enable.cir) also works with a standalone ngspice installation.

## Hardware facts and bring-up gates

No physical NOVA assembly was tested. All pins in [pins.h](firmware/include/pins.h) remain candidates. The simulator, Wokwi configuration, RC transient and manufactured board require separate validation.

1. Review [electrical limits](docs/ELECTRICAL.md) and the [validation matrix](PROJECT_STATUS.md). Resolve the power envelope, current contract, thermal design and inrush first. Confirm exact package drawings, OLED input order and supply limits, touch stack, interference, antenna clearance, USB pair impedance and manufacturer drill capabilities.
2. With the target unpowered, verify polarity and continuity, especially EN, BOOT, 3V3, GND, CC resistors, USB data polarity in both plug orientations, and OLED GND-first order. Inspect solder bridges, thermal pad joints and sensor orientation.
3. Use an isolated, current-limited, characterized 5.0 V fixture before connecting a computer. Keep rover hardware separate. Monitor TP3 and TP2 relative to TP1, startup waveform, current, U2 temperature and reset release. Stop on abnormal current, heat or voltage. Do not backfeed test points. The fuse does not enforce USB power negotiation. Qualify inrush and rail peaks before any host connection.
4. **Only after explicit upload approval**, confirm wheels raised, motors unplugged and the intended isolated S3 port positively identified. Hold BOOT, pulse RESET, then release BOOT per [Espressif's boot-mode guide](https://docs.espressif.com/projects/esptool/en/latest/esp32s3/advanced-topics/boot-mode-selection.html). In firmware/ use `pio run -e nova -t upload --upload-port <verified-port>` with the actual device name. Reset and identify the re-enumerated CDC port for `pio device monitor -b 115200 -p <verified-port>`. No upload was run during development.
5. Keep the touch pad clear for calibration. Check the three client addresses, I²C rise times, frame timing, accelerometer direction, environmental bias, color order and sound. Repeat in the enclosure. Document every measurement and update the candidate mapping only after physical verification.
