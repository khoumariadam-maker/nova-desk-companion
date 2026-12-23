# NOVA A · PCB design review

**Prototype only.** Open [the project](../hardware/kicad/NOVA.kicad_pro) in KiCad 10, then PCB Editor. Refill zones with B, select Inspect → Design Rules Checker, enable schematic parity, and open View → 3D Viewer. Use the [plots](../hardware/previews/) for layer review. The backside SVG views are mirrored for viewing from the rear. The [manufacturing set](../hardware/manufacturing/) is draft.

## Final verification on 20 December 2026

[KiCad 10.0.8 DRC](review-drc.txt) with [input hashes and CLI output](review-inputs.txt) returned **0 errors, 2 warnings, 0 unconnected items and 0 parity issues**. The graph check found **0 disconnected assigned nets** and **0 unrouted connections**. The two silk warnings are still recorded. All 56 footprints remain unverified against samples and assembler tooling.

The [plot audit](pcb-plots.txt) checked nine Gerber layers, six SVG plots, the SMD placement list (20 top, 23 bottom) and Excellon drill records (172 plated, 6 non-plated). J1 appears in the SMD placement list despite its mechanical stakes. Verify assembly handling separately. The job reports 60.05 mm extents including the 0.05 mm outline stroke. The Edge.Cuts centreline is 60.00 mm.

Native KiCad ray traces of the [front](../hardware/previews/pcb-A-top.png) and [rear](../hardware/previews/pcb-A-bottom.png) show the PCB and available library models. The plug-in OLED is represented by its header. The tighter front and back crops are supplementary. These are visual aids for checking orientation. Confirm dimensions on samples.

## Physical arrangement

The 60 × 60 mm two-layer outline has R4 corners. Coordinates below are millimetres measured right and down from the upper left, with the board facing you. KiCad editor origin offset is (+100,+70). Nominal thickness is 1.60 mm, with 35 µm copper, black solder mask, white silk and ENIG specified in the stack. The substrate and finish are design targets.

| Item | Position / requirement |
|---|---|
| H1–H4 | Ø2.2 NPTH at (4,4), (56,4), (56,56), (4,56). Use insulating hardware. |
| U1 | (6.68,25), turned 90°. Antenna extends about 6.1 mm beyond the left edge. Keep it clear of metal in the enclosure. |
| E1 | Ø10 copper circle at (30,7), under intact mask with no paste. Keep overlay insulating. |
| J2 | 2.54 pitch, y17. Pin 1 at x26.19 then +3V3, SCL and SDA to the right. Reserve 28 × 28 mm around (30,30) and at least 6 mm front standoff above U1. Confirm actual panel mounting. |
| D1, D2 | Centres (11,40) and (49,40). Pin 1 +5V is upper left on both. |
| SW1, SW2 | (13,51) and (47,51). D3 power indication at (47,56). |
| J1 | Top-mounted at (30,56.325). GCT footprint board-edge line lands at y60. Verify plug shoulder and overmould. |
| U4, U5 | Rear at (37,25), (54,12). U4 pin 1 is upper right seen from front. Keep vent clear over U5. |
| BZ1 | Rear at (45,29). Allow acoustic port and clearance around the transducer. |

## Routing evidence and trade-offs

The generated [audit](pcb-audit.txt) reads KiCad's connectivity graph, checks all 149 named pin assignments against the BOM manifest and checks segment/via counts against the simulator export. All 27 assigned nets have connected physical pads. The board has 56 footprints, 304 segments, 152 vias and two GND pours. All **19 distinct land patterns / 56 instances** still require physical and assembler review. Pad coordinates were read from installed libraries and checked through connectivity, native placement and DRC. The custom electrode is in NOVA.pretty. No fabricated boards or incoming component samples were measured.

- The main rails are 0.55 mm with smaller local necks. For a 50 mm run of 35 µm copper at 20 °C, using ρ ≈ 1.72 × 10⁻⁸ Ω·m, a 30 mV drop target at 0.75 A requires w ≥ ρLI/(tΔV) ≈ 0.614 mm. At the actual 0.55 mm, that hypothetical full 50 mm run drops about 34 mV and dissipates 25 mW. A 0.5 A branch needs about 0.410 mm for 30 mV. Short 0.25/0.38 mm branches feed smaller loads. The 0.20 mm VBUS stub biases U3. With temperature, etch tolerance, via and connector resistance, validate headroom on a real board. Widen high-current trunks in the next spin. Qualify the regulator thermally.
- Native USB uses a hand-routed, via-free F.Cu pair with 0.20 mm tracks, an ESD flow-through path at U3 and series resistors adjacent to U1. The drawn totals including connector branches are 25.48 mm D+ and 25.69 mm D− from connector network through U3 to the resistors, then 1.94 and 1.93 mm to U1. These are sums of segment lengths, not electrical skew. Rear routing was restricted beneath the main diagonal. Fanout, clamp supply and return discontinuities still require inspection. **90 Ω differential impedance is unverified** and likely needs new widths/gap or a different stack. Obtain a field-solved geometry and verify enumeration in both orientations.
- [Espressif’s layout guide](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/pcb-layout-design.html) informed the module overhang, copper keep-out, nearby C3/C4, stitching, USB routing and electrode diameter. The two-sided assembly and broken reference plane are compromises. U1's library land pattern includes twelve Ø0.20 plated thermal holes. Confirm solder wicking and paste stencil treatment. The antenna courtyard projects beyond the left edge.
- GND pours on both sides stop short of the electrode. The 38.92 mm PAD connection to R9 changes layers and runs near digital lines. The design omits a dedicated driven guard and hatched surround. Characterize noise with RGB and OLED active, tune threshold through the actual overlay and revisit routing if false triggers occur. Check RF performance with the OLED, case and USB cable fitted.
- Standard J1 has about 0.1944 mm hole-to-copper clearance next to locating pegs. The project requires a process supporting a 0.19 mm hole clearance and Ø0.20 mm thermal drills. The initial 0.20/0.30 mm rules rejected these standard features. Confirm tolerances with a fabricator before release. Signal vias are Ø0.60 with Ø0.30 drills. Check annular ring, mask slivers, via tenting, mixed-technology connector assembly, polarity and footprint rotations against actual order codes.

## Rebuild and checks

These commands were run from the parent of NOVA on Windows. Generation replaces PCB and simulator data. Treat manual PCB edits as authoritative unless deliberately regenerating. Keep the schematic XML current for NC names.

```powershell
D:/KiCad/bin/python.exe NOVA/scripts/pcb.py
python NOVA/scripts/pcb_finish.py
D:/KiCad/bin/python.exe NOVA/scripts/pcb_sync.py
python NOVA/scripts/pcb_finish.py
D:/KiCad/bin/python.exe NOVA/scripts/pcb_imu.py
D:/KiCad/bin/python.exe NOVA/scripts/check_pcb.py
D:/KiCad/bin/kicad-cli.exe pcb drc --schematic-parity --output NOVA/docs/pcb-drc.txt NOVA/hardware/kicad/NOVA.kicad_pcb
python NOVA/scripts/export_pcb.py --plots-only
python NOVA/scripts/check_plots.py
```

The [routing log](pcb-build.txt) records the initial automated routes. The sync pass then adds field data and local ground returns. The [audit](pcb-audit.txt) reports the final counts. [Final DRC and parity](review-drc.txt), [plot commands](pcb-plots-export.txt) and [plot checks](pcb-plots.txt) are the final review evidence. Windows blocked optional CLI registry access inside the sandbox. The export exit codes and files were checked independently.

An initial ground path entered the no-copper area beneath U4. The dedicated pcb_imu.py pass now fans out both MPU ground pads on the outside of the package and refills both layers. The standalone [error-only report](check.txt) ran on a duplicate of the final native board with the same project settings, using the command below. The earlier pcb-drc.txt, pcb-parity.txt and pcb-export.txt may predate this routing fix. Use the dated review evidence linked above.

```powershell
D:/KiCad/bin/kicad-cli.exe pcb drc --severity-error --output NOVA/docs/check.txt NOVA/docs/pcb-check.kicad_pcb
```

Two silk-edge warnings were reported where the stock U1 outline crosses the left edge at y15.8 and y34.2. Leave the antenna projecting beyond the edge, and have CAM clip this silk to the board. Do not move U1 inward to remove these warnings. Check the reference footprint keep-out after any library update.


The final overview renders use these commands. The separate 1200 px render attempt on an earlier board was stopped. The optional Python WriteDRCReport attempt hit a KiCad Pgm assertion, so the CLI reports above are authoritative.

```powershell
D:/KiCad/bin/kicad-cli.exe pcb render --side top --use-board-stackup-colors --zoom 0.73 --rotate "-25,10,10" --width 460 --height 405 --quality basic --output NOVA/hardware/previews/pcb-A-top.png NOVA/hardware/kicad/NOVA.kicad_pcb
D:/KiCad/bin/kicad-cli.exe pcb render --side bottom --use-board-stackup-colors --zoom 0.73 --rotate "-25,10,10" --width 460 --height 405 --quality basic --output NOVA/hardware/previews/pcb-A-bottom.png NOVA/hardware/kicad/NOVA.kicad_pcb
```
