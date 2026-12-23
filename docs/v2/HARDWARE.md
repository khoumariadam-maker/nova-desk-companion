# Rev B • Awakening interface carrier

**Hold fabrication, battery connection and powered tests.** KiCad connectivity and host calculations are verified below. No power, motion, RF, charge, USB enumeration, optical, acoustic or physical measurements were made. The chosen architecture separates an inexpensive DevKit experiment from a future integrated product. [Compare the prototype costs](PRICING.md).

![KiCad render of the Rev B carrier](../../hardware/v2/carrier.png)

## What is designed

The editable [KiCad 10 project](../../hardware/v2/NOVA.kicad_pro) reuses the Rev A USB-C sink, reset, regulator, inertial and climate sensors, touch, piezo, OLED bus and RGB circuitry. Rev B changes U1, routes 20 additional GPIO, adds six headers and two bias resistors and keeps the original 60 × 60 mm mounting geometry. It is a 3.3 V logic carrier. Its separate camera, microphone, amplifier, range, light, battery and actuator modules are interface specifications. The native files end at the headers. The power and motor subsystems described below still need circuit design and physical review.

| Review item | Artifact |
|---|---|
| Electrical connectivity | [Schematic](../../hardware/v2/NOVA.kicad_sch), [PDF](../../hardware/v2/NOVA.pdf), [SVG](../../hardware/v2/NOVA.svg), [symbol library](../../hardware/v2/NOVA.kicad_sym), [netlist](../../hardware/v2/NOVA.net), [XML](../../hardware/v2/NOVA.xml) |
| Layout | [PCB](../../hardware/v2/NOVA.kicad_pcb), copper [front](../../hardware/v2/F-copper.svg) and [rear](../../hardware/v2/B-copper.svg), assembly [front](../../hardware/v2/F-assembly.svg) and [rear](../../hardware/v2/B-assembly.svg). Rear SVGs are mirrored. |
| Parts and integration | [BOM](../../hardware/v2/NOVA.csv), [pad manifest](../../hardware/v2/parts.json), [STEP](../../hardware/v2/NOVA.step), [export warnings](../../hardware/v2/step-log.txt), [draft plots](../../hardware/v2/DRAFT/README.md) |
| Reference design | [Rev A electrical analysis](../ELECTRICAL.md), [manufacturer references](../../hardware/datasheets/README.md), [original layout](../PCB.md) |

## Processor and interfaces

Use the ESP32-S3-WROOM-1-N16R8 with 16 MB flash and 8 MB octal PSRAM. A single S3 minimizes idle power, configuration state and component count. Keep operation local. Start without camera capture or radio. Compare the [module pin table](https://documentation.espressif.com/esp32-s3-wroom-1_wroom-1u_datasheet_en.pdf#page=12) with the [hardware checklist](https://documentation.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/schematic-checklist.html). GPIO35–37 are reserved for octal memory. Do not load GPIO3, 45 or 46 at boot. GPIO0 retains the ROM download switch. Keep GPIO19/20 for native USB and 43/44 for UART0. On Rev B, GPIO39–42 are camera signals, so external pad JTAG conflicts. Some DevKits drive an LED on GPIO48 or 38. Check the exact variant, isolate conflicts or defer camera tests. The Wokwi knobs on 1/2 belong to a different build.

Every pin remains a **candidate** per [pins.h](../../firmware/include/pins.h). Pin numbers below follow KiCad pad order starting at the square pin. Cable orientation must be checked by continuity. Do not assume that a purchased adapter matches a header.

| Header | Pitch | Signals from pin 1 | Firmware resource and constraints |
|---|---|---|---|
| J1 | USB-C | USB 2.0 sink and data | GPIO19 D− and 20 D+, ESD array, two 22 Ω series resistors, two independent 5.1 kΩ Rd. No PD or advertised-current detector. |
| J2 | 2.54 mm | GND, 3V3, SCL, SDA | GPIO9/8. Keep the 128 × 64 SSD1306 at 0x3C. Use a checked harness for the head. |
| J3 | 1.27 mm | SIOD, SIOC, GND, XCLK, VSYNC, HREF, PCLK, GND, D7, 3V3 | GPIO1, 2, –, 42, 41, 40, 39, –, 38, –. Dedicated second control bus. |
| J4 | 1.27 mm | D6, D5, GND, D4, D3, D2, D1, D0, GND, GND | GPIO48, 47, –, 14, 13, 12, 11, 10, –, –. 8-bit parallel LCD_CAM input. |
| J5 | 1.27 mm | GND, BCLK, WS, MIC_DATA, AMP_DATA, 3V3 | GPIO7, 15, 18 RX, 21 TX. Microphone supply only. External amplifier supply with common signal reference. |
| J6 | 2.54 mm | GND, PAN, TILT | GPIO5/6 with 100 kΩ pull-downs. **Signal header only. Never plug a servo into J6.** |
| J7 | 2.54 mm | GND, 3V3, SCL, SDA | Shared I²C expansion. Check passive pull-ups on every breakout. |
| J8 | 2.54 mm | GND, fused 5 V, RGB_IN | GPIO16 through U6 and R11. Populate remote pixels with local bypass and leave D1/D2 unpopulated, or fit D1/D2 and leave J8 unused. |
| Local | On PCB | E1 touch, BZ1 piezo, U4 IMU, U5 climate | GPIO4 touch, 17 tone. MPU-6050 at 0x68 and BME280 at 0x76. No interrupt lines routed. |

All available non-reserved module signals are allocated. The 20 additional GPIO are checked against the firmware map in [check_b.py](../../scripts/v2/check_b.py). Camera reset and power-down need defined states on an adapter. Hardware privacy should use independent physical disconnection or shutters. No free GPIO remains for a second touch region, active camera power control or a direct motor enable. Use a separately addressed I²C controller for additional electrodes and low-rate enables after a safety review. High-speed signals stay on the S3. The board E1 pad will need a dielectric window or electrode redesign to detect head touches through the moving shell.

**Bus scheduling.** The J7 candidates are a regulated and level-compatible [VL53L1X](https://www.st.com/resource/en/datasheet/vl53l1x.pdf) at 7-bit 0x29 (0x52 write byte), BH1750 at candidate 0x23 and [MAX17048](https://www.analog.com/en/products/MAX17048.html) gauge at candidate 0x36. Verify address straps and gauge pull-up backfeed when logic is off. The [Rev A rise-time calculation](../ELECTRICAL.md) leaves about 161 pF total bus capacitance with 2.2 kΩ pulls at 400 kHz. Include the moving harness. An OLED frame needs at least 23.76 ms with 64-byte chunks. At 20 frames/s the payload occupies 47.5% of the bus. A 14-byte read with three overhead bytes at 50 Hz adds about 1.9%. Interleave reads between display chunks, bound retries and reduce frame rate or send dirty pages when wiring forces slower operation. The current firmware must be profiled before assuming these deadlines.

**Vision and sound.** Use a local OV2640 module supported by [Espressif's camera driver](https://github.com/espressif/esp32-camera). Require level translation and regulation for the chosen module. J3/J4 are lab breakouts and cannot accept a raw camera FPC. For a moving head, qualify a short impedance-controlled flex with ground returns or relocate processing into the head. D0–D7 PCB traces span 4.76–11.36 mm, PCLK 10.48 mm, XCLK 10.41 mm. The cable, via stubs, edge rates and broken planes dominate uncertainty. Verify setup/hold, overshoot and crosstalk at the receiver before using full clock speed. Add source-series tuning positions on a new layout if needed. Do not run parallel camera clocks through loose servo wires.

The S3 has [two I²S controllers and separate LCD_CAM](https://docs.espressif.com/projects/esp-techpedia/en/latest/esp-friends/get-started/case-study/peripherals-examples/peripheral-description.html). Reserve one full-duplex standard I²S port with common clocks, two 32-bit slots at 16 kHz giving 1.024 MHz BCLK. Select a 3.3 V I²S MEMS module compatible with that clock and channel format. Pair with a [MAX98357A](https://www.analog.com/en/products/MAX98357A.html) module and suitably rated miniature speaker. Set gain and shutdown on the module. Route bridge outputs as a pair away from the microphone, touch and RF areas. Neither speaker lead is ground. Use local amplifier bulk capacitance and separate supply wiring. The piezo remains a cheaper sound option.

Reserve separate [LEDC](https://docs.espressif.com/projects/esp-idf/en/latest/esp32s3/api-reference/peripherals/ledc.html) timers for the existing piezo (channel 0), future camera XCLK (channel 2) and two future servo signals sharing one frequency (channels 4 and 5). Explicitly assign timers in the driver, since camera examples often claim timer 0. Check SoC common clock and divider constraints before initialization. Keep RMT TX0 for RGB. These are reservations only. There is no active motor output, camera or microphone driver.

## Memory and scheduling envelope

| Budget | Calculation or decision |
|---|---|
| Internal SRAM | Keep DMA-capable buffers, ISRs and time-critical stacks internal. Two 1,024-byte OLED frames, 8 × 1,024-byte audio DMA blocks and two 16 KiB camera staging buffers consume 42 KiB before driver and RTOS overhead. Confirm largest free block and low-water marks with radio active. |
| PSRAM | Two QVGA RGB565 frames use 307,200 bytes. One 160 × 120 grayscale plane uses 19,200 bytes. A 1 s mono 16-bit audio buffer uses 32,000 bytes. Reserve a provisional 2 MiB arena for inference. This fits nominal capacity, subject to model choice, fragmentation and bandwidth. |
| Flash | Installed Arduino default_16MB.csv has two 0x640000 app slots (6.25 MiB each) and 0x360000 SPIFFS (3.375 MiB). Verify actual flash ID and OPI PSRAM on the built module. No voice or face model is budgeted as measured. |
| CPU | At 5 Hz vision, allow 80 ms per frame or 40% of one core. At 10 ms audio cadence reserve 2 ms/block or 20% of one core. These are scheduling targets. Measure p95, dropped frames and DMA starvation with simultaneous I²C, RMT and radio. Defer optional work when late. |
| Wireless and updates | USB serial first. Keep BLE and local Wi-Fi disabled until power is qualified. For future OTA, use authenticated local discovery, signed images, two slots, post-boot self-test, rollback and sufficient supply reserve. No OTA service or credentials are provisioned here. |

A second processor becomes attractive only if profiling shows repeated missed audio windows, excessive vision latency or unusable DVP flex timing after lowering resolution and duty cycle. A head-mounted vision module could send bounding boxes and confidence over a low-rate link. This also avoids continuous raw-frame transfer.

## Electrical and autonomy limits

The [calculation test](../../scripts/v2/power.cjs) checks the [Studio mode model](../../studio/brain.js) and writes [all eight estimates](../../hardware/v2/power.txt). Values are assumptions, including external loads expressed as equivalent current at 5 V. They do not constitute a supply specification.

| Scenario | LDO load | Carrier input | Off-board load | 5 V equivalent | LDO heat |
|---|---:|---:|---:|---:|---:|
| Active | 146 mA | 166 mA | 0 | 830 mW | 248 mW |
| Interactive | 246 mA | 266 mA | 400 mA | 3,330 mW | 418 mW |
| Concurrent stress | 540 mA | 667 mA | 2,100 mA | 13,835 mW | 918 mW |

The base [Rev A allowances](../ELECTRICAL.md) include 80 mA MCU, 25 mA display, 5 mA IMU/climate, 6 mA bias/sound, 2 mA regulator/buffer and 18 mA cheeks. Add 30 mA for auxiliary sensors and, while interacting, 100 mA camera, 100 mA external audio and 150 mA per moving servo. Stress uses the Rev A radio and bright pixel case and a provisional **1 A per stalled servo**. [TowerPro SG90 Analog](https://towerpro.com.tw/product/sg90-analog/) gives 1.8 kgf·cm stall torque at 4.8 V without a guaranteed stall-current figure. Measure actual sample current under a separately authorized, protected test. Doubling that allowance to 2 A per axis raises the equivalent stress to 23.835 W. Actual current can exceed this screen.

The stress case **fails** the 500 mA host budget even with separate motors. At 40 °C ambient the [ST LDL1117](https://www.st.com/resource/en/datasheet/ldl1117.pdf) screening value of 120 °C/W gives approximately 150 °C junction under sustained stress. Copper and enclosure change this result. Do not run that load. The thermally derated fuse, pixel voltage ceiling, USB inrush, cable drop and source authorization limits from Rev A remain. A future 3.3 V buck with transient margin, input current control and conditioned LED rail is required for full operation. A separate motor supply, hardware cutoff, current limiting, local energy storage and independently inhibited level-compatible buffers must precede any actuator test. Weak pulls do not prevent boot glitches. Keep high-current returns out of the USB and sensor paths. Combine references at a defined supply point and verify unpowered I/O leakage.

**Proposed portable power path, pending engineering review**

```text
USB-C   → negotiated input limit + ESD + reverse blocking
        → 1S power-path charger → system rail → regulated 3V3 logic
                ↕                         └→ switched LED/audio converter
     protected 1S pack + NTC + gauge
Separate motor source → protected disconnect → pan and tilt distribution
```

Evaluate [TI BQ24074](https://www.ti.com/product/BQ24074) with a qualified protected 4.2 V termination pack, NTC network, current limits derived from pack and authorized input, and independent overcurrent, undervoltage and short protection. Its system output is unsuitable as a direct 5 V servo source. Charger dissipation scales roughly as (input voltage − cell voltage) × charge current plus system-path losses. Review charge termination under load, cell temperature, cable reversal, simultaneous USB sources, pack swelling space, enclosure heat and brownout recovery with qualified personnel. The gauge does not protect the cell. There is no charger or battery input on this PCB. Do not attach a pack to a header, test point or USB rail.

For a hypothetical 2,000 mAh, 3.7 V pack with 80% usable energy and 85% conversion, delivered energy is 5.032 Wh. Full-charge runtime at constant 830 mW is 6.06 h. The default activity setting adds 8 × 25 mW, reducing it to 4.89 h. The interactive 1.51 h figure assumes one theoretical source for all loads. Even at 3.7 V the stress current would be 13.835/(3.7 × 0.85) ≈ 4.40 A. This rejects an unqualified single-cell all-load design. Charging in Studio subtracts a constant 1.8 W at the battery side. Actual taper, temperature and current limits are omitted. Standby, light sleep, deep sleep, low and critical targets are 240/65/5/380/20 mW respectively. Deep sleep needs rail gating, power LED isolation and low quiescent current. The existing LDO, D3 and always-powered sensors cannot be assumed to meet that target.

## Physical interfaces and verification

- Use the original 60 × 60 × 1.6 mm, R4 outline. M2 insulating hardware uses four 2.2 mm NPTH holes at x/y 4 or 56 mm from the top left. USB is centered on the rear edge. Check plug overmould clearance and bend radii, especially J5 near reset and J4 near U1. Keep the BME vent free. STEP uses board center origin and omits U4 because its installed model was missing. Allow the 4 × 4 mm package and solder clearance on the underside. Harnesses and plug-in modules are absent.
- The antenna projects about 6.1 mm beyond the left edge. Preserve open space around it and target 15 mm separation from metal, wiring, cells and servo hardware per [Espressif layout guidance](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/pcb-layout-design.html). Check detuning in the assembled enclosure. The USB pair retains 25.48/25.69 mm summed branch lengths before its series resistors. Obtain a 90 Ω differential stackup and verify continuous return paths. DRC cannot verify impedance.
- KiCad standard libraries supply the new headers and resistors. [Harwin M50 single-row drawing](https://cdn.harwin.com/pdfs/Harwin_PC_PCB_Connectors.pdf#page=25) gives 1.27 mm pitch and 0.40 mm square contacts. Its suggested 0.60 mm hole differs from the stock 0.65 mm drill. Check finished-hole tolerances, retention, matching sockets and pad annuli. The M50 references are candidates. Exact 2.54 mm headers, orientation, solder process, OLED order, 0.20 mm U1 thermal drills and 0.19 mm J1 hole clearance remain open. Validate all 22 patterns against manufacturer drawings and actual samples. Avoid unkeyed production harnesses.
- [ERC](../../hardware/v2/erc.rpt) found zero violations. [DRC](../../hardware/v2/drc.rpt) found zero errors, zero unconnected pads and two inherited U1 silkscreen edge warnings. [Parity and input hashes](../../hardware/v2/review.txt) show zero footprint parity errors. Review ignored checks in both reports. Registry settings access was denied, but KiCad produced reports and successful exports. The review used byte-identical copies of only referenced libraries. Preserve antenna position and clip the stock outline during CAM review.
- The first connector placement collided with existing copper and rear courtyards. Relocation and rerouting resolved these. [Second review](../../hardware/v2/superseded-r2.rpt) caught touch, SCL and ground opens. [Third](../../hardware/v2/superseded-r3.rpt) and [fourth](../../hardware/v2/superseded-r4.rpt) isolated the remaining ground returns. Explicit return routing resolved them. [Independent graph and export check](../../hardware/v2/audit.txt) matched 64 references and 209 assigned pins on 47 nets, 497 segments, 158 vias and two zones. Nine Gerbers and two drills have terminators, placement contains 52 unique references including alternatives, SVGs parse and the STEP file terminates. Gerber rendering, DFM, EMC and fabrication release remain open.

## Reproduce from NOVA

The first two commands regenerate Rev B from Rev A and replace generated Rev B files. Preserve manual edits separately. KiCad 10 Python may print SWIG ownership warnings on exit. Verify the saved file independently using the final check. Windows paths below match this workstation.

```powershell
python scripts/v2/schematic_b.py
D:/KiCad/bin/python.exe scripts/v2/carrier.py
python scripts/v2/review_b.py
python scripts/v2/plots.py
D:/KiCad/bin/kicad-cli.exe pcb export step --force --subst-models --user-origin 130x100mm --output hardware/v2/NOVA.step hardware/v2/NOVA.kicad_pcb
D:/KiCad/bin/python.exe scripts/v2/check_b.py
node scripts/v2/power.cjs
```

Next, prototype one module at a time on the DevKit. Resolve supply, interlock and RF constraints before designing the final integrated PCB. Repeat continuity, rise-time, power, thermal, camera timing and clearance checks with the intended cable set and all actuation disabled. No authorization for physical work is implied.
