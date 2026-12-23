# Test evidence • 2026-12-19 to 2026-12-20

All relative paths below start at NOVA. No connected device, remote deployment or package installation was used for validation.

## Behavior

`python scripts/sync.py` generated simulator/data.js. `node tests/compare.cjs` compared this copy with firmware/behavior.json and the part manifest, checked every exported numbered pad, compiled [the replay harness](../tests/replay.cpp) with g++ and compared 50 input samples against the [JavaScript policy](../simulator/engine.js). The output reported 56 matching references and no state mismatches. The sequence of state changes was

```text
IDLE → HAPPY → EXCITED → ANGRY → IDLE → CURIOUS → IDLE → SURPRISED
→ IDLE → SURPRISED → DIZZY → IDLE → SAD → IDLE → SAD → IDLE
→ SLEEPY → SLEEPING → HAPPY → SLEEPING
```

This checks selected state decisions, excluding the manual preview override, sensor bus transactions, renderers and real-time scheduling. The final board acquired KiCad's per-pin no-connect names. The original blank-name comparison rejected U1 pad 5. The revised check accepts a private net only for an intentional NC with matching reference and pin, and rejects attached tracks. The full trace passed again. See the [firmware validation](../firmware/VALIDATION.md) for separate embedded build results.

## Browser

`python -u tests/ui.py` ran the [Playwright suite](../tests/ui.py) from file:// in installed Chromium. Earlier runs exposed lost rapid taps on slow frames, a conflicting symbol in motion handling and a search selector spanning two tables. Timing now advances independently of rendering and on inputs. The search operates only inside the BOM. The rerun returned exit 0 with the following groups completed.

- Ten expression controls.
- Touch, hold, rapid taps, wake, tilt, shake, fault, environment, sound toggle, boot, reset, logs, viewport.
- Board, sensors, state table, BOM cross-probe, schematic image.
- Seven gallery entries loaded, including both KiCad 3D views, both copper and fabrication plot pairs, and the enclosure illustration.
- No horizontal page overflow in 24 layout checks. Six tabs at 1440 × 900, 1280 × 720, 390 × 844 and 360 × 800.
- No JavaScript or resource failures.

`python tests/preview.py 1440x900 390x844 1280x720 1280x800-schematic 1280x800-sensors` captured [desktop](1440x900.png), [phone](390x844.png), [compact](1280x720.png), [schematic](1280x800-schematic.png) and [sensor](1280x800-sensors.png) views. Frames per second varied under concurrent compilation and headless rendering. Audio output quality, physical phones and non-Chromium engines remain unchecked.

## Electrical model

`D:/KiCad/bin/python.exe scripts/spice.py` ran [enable.cir](../hardware/simulation/enable.cir) through KiCad's ngspice-46 shared library. [Raw transcript](../hardware/simulation/enable.txt) records 11,064 transient samples. Library startup warned that spinit was unavailable. Only built-in R, C, source and idealized switch primitives were needed. With a 10 µs supply ramp, EN crossed 2.086 V after 10.005 ms, held at 0.660 mV with the modeled switch closed and crossed again at 69.9995 ms after a nominal release at 60 ms. The three script bounds passed. No regulator, MCU, tolerance sweep, USB, LED, RF or sensor behavior was simulated electrically.

## Mechanical

`python mechanical/case.py` and `python mechanical/explode.py` generated matching parametric profiles and closed triangle meshes. The initial triangulation split circular chords unnecessarily and failed its edge check. Restricting added samples to horizontal and vertical spans fixed the mismatch. The final checks in [case.py](../mechanical/case.py) require each directed edge once with its opposite, non-degenerate facets and positive signed volume.

| Mesh | Triangles | Volume (mm³) |
|---|---:|---:|
| Tray | 6,052 | 18,143.5 |
| Bezel | 6,670 | 17,537.1 |
| Cradle | 624 | 13,934.4 |

No slicer, physical fit test or OpenSCAD parser was run.

## Final PCB review

The final package check matched all three input hashes and confirmed both 3D PNGs were newer than the board. It found nine matching Gerbers, two completed drill files, 43 unique placement references, parseable SVGs and 153 resolved local Markdown links. Reports with filenames starting with `superseded-` are diagnostic records from earlier board revisions.

The first ground repair passed pin connectivity but crossed a motion-sensor keep-out. The next revision cleared that violation while leaving one ground island. The final layout repairs both. The full installed libraries were slow to scan. Running `python scripts/review.py` made a temporary, byte-checked copy of the PCB, schematic, project settings and the 19 referenced footprints. It mapped the library paths in that temporary copy to those specific files and ran KiCad 10.0.8 with schematic parity. No geometry, checks or constraints were suppressed by the script. The [input hashes](review-inputs.txt) identify the checked files. The report lists KiCad's configured ignored checks.

The [final check](review-drc.txt) records only two U1 silkscreen boundary warnings. The [pad graph](pcb-audit.txt) and separate [error-only check](check.txt) agree on connectivity. `python tests/package.py` inspects the Gerber job, file terminators, board timestamps, placement references, SVG syntax and local Markdown links. The plot record and actual limits are in [PCB.md](PCB.md).
