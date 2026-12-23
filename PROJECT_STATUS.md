# NOVA • revision A • 2026-12-20

| Track | Progress |
|---|---|
| Environment | Survey complete, see ENVIRONMENT_REPORT.md |
| Architecture | Candidate GPIO, bus and 56-reference manifest defined |
| UX | Six offline views built. Chromium interactions and responsive layout checks passed |
| Circuit / PCB | ERC clean. DRC has two silkscreen warnings at the antenna overhang. All named nets connected |
| Firmware | Both PlatformIO builds, native tests and 50-sample C++ to browser replay passed |
| Electrical model | ngspice-46 completed enable RC transient |
| Mechanical | 80 × 68 × 24 mm shell, two supports and assembly drawing. Three closed mesh files |
| Release | Engineering draft. Physical validation outstanding |

No hardware connected or programmed by this project.

**Current review.** Use [review-drc.txt](docs/review-drc.txt) with [review-inputs.txt](docs/review-inputs.txt). Earlier review files and render attempts may describe superseded routing. The two warning locations are the stock U1 outline crossing the left edge. Clip the outline in CAM and check with the manufacturer. Keep the antenna beyond the edge.

**Release blockers.** Check the supply and allowed USB current before host connection. The legacy pixel voltage ceiling and unmeasured inrush restrict Rev A to a characterized fixture. Confirm USB impedance, return continuity, regulator heat, thermal-hole and connector tolerances, RF clearance, exact OLED carrier, touch extension and case fit. [Electrical review](docs/ELECTRICAL.md) and [PCB review](docs/PCB.md) detail these limits. No manufacturing approval is implied.

## Validation matrix

PASS covers the named test only. FAIL records a failed check. UNVERIFIED means the result is unknown. BLOCKED describes a check that requires a missing dependency. SIMULATED means that only a model was exercised.

| Scope | Status | Evidence or outstanding need |
|---|---|---|
| KiCad schematic ERC | PASS | [0 errors, 0 warnings](hardware/previews/ERC.rpt), subject to the report's ignored checks |
| Export and manifest checks | PASS | [56 references, 149 assigned pins, 43 NC, 27 named nets](docs/SCHEMATIC_CHECKS.md) |
| Final PCB rule errors and parity | PASS | [KiCad report](docs/review-drc.txt) and [input hashes](docs/review-inputs.txt). 0 errors, 2 silk warnings, 0 schematic parity issues |
| PCB connectivity | PASS | [Audit](docs/pcb-audit.txt) and [DRC](docs/review-drc.txt). 0 unconnected named nets, 0 unrouted connections, 304 track segments, 152 vias, 2 ground zones |
| CAM file structure | PASS | [Export log](docs/pcb-plots-export.txt) and [checks](docs/pcb-plots.txt). 9 Gerbers, 172 plated and 6 non-plated drill records, 43 SMD placements and 6 SVGs. DFM is pending |
| Physical footprints | UNVERIFIED | 19 unique patterns, 56 instances. Validate manufacturer dimensions, pad numbers, pitch, polarity, position and rotation with actual parts |
| ESP32-S3 build and Wokwi build | PASS | [Both linked successfully](firmware/VALIDATION.md). Physical target uses 20,820 bytes static RAM and 303,077 bytes application flash |
| Firmware unit tests | PASS | [Host assertions](firmware/VALIDATION.md) cover gestures, timing, sensors and rollover. [C++ raster output](firmware/test/frames.svg) |
| Browser interactions and layout | PASS | [Chromium tests](docs/TESTS.md), all six views and four viewport sizes |
| Behavior parity | PASS | [50 matching samples](docs/TESTS.md), ten emotions, separate C++ and JS implementations |
| Browser telemetry and power | SIMULATED | [Model boundaries](simulator/README.md). Generated sensor inputs and heuristic power only |
| Wokwi wiring and build references | PASS | [Static checks](firmware/VALIDATION.md) cover nine parts, 27 connections, pins and binary signatures |
| Wokwi runtime | UNVERIFIED | No authenticated simulator session. See [supported components and substitutions](hardware/simulation/README.md) |
| EN transient | SIMULATED | [ngspice output](hardware/simulation/enable.txt), 10.005 ms to 63.2% with idealized supply and switch |
| Mechanical topology | PASS | [Three closed oriented meshes](docs/TESTS.md). [Construction and assembly](mechanical/README.md) |
| OpenSCAD render | BLOCKED | No OpenSCAD executable found. Python generated STL meshes directly |
| Fit, electrical operation, RF, USB, thermals and ESD | UNVERIFIED | No samples, assembly, power-up or bench measurements. See [bring-up sequence](README.md) |
