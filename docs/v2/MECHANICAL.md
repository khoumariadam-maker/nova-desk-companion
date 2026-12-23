# Awakening · mechanical fit study

[Exploded drawing](../../mechanical/v2/exploded.svg) · [Parametric source](../../mechanical/v2/model.py) · [Chassis STEP](../../mechanical/v2/awakening.step) · [Assembly with PCB](../../mechanical/v2/assembly.step) · [Computed checks](../../mechanical/v2/checks.json) · [Translator log](../../mechanical/v2/step-check.txt)

![NOVA assembly](../../mechanical/v2/exploded.svg)

**Prototype only.** This is an unpowered dimensional study of a two-axis desktop mechanism. There has been no printing, load test, powered travel, battery qualification or optical alignment. Use an inert gauge in the optional plinth. No battery harness or charging path has been qualified. Keep actuator output disabled. The [V1 design](../../mechanical/README.md) remains separate.

## Datums and choices

All lengths are millimetres. From desk centre, +X is right as seen by the user, +Y points away from the user, +Z points up. The optional plinth lies below Z0. Width × height × depth are quoted in that order. The 100 × 118 × 100 neutral envelope covers the chassis. Decorative covers, screw heads, glass and cable need additional space. The browser uses a larger face by default for readability. Use its physical display size when comparing geometry.

| Assembly | Geometry and design constraint |
|---|---|
| [Base](../../mechanical/v2/base.stl) and [deck](../../mechanical/v2/deck.stl) | 90 × 34 × 100, R15, 2.4 walls. Four lid posts at (±37, ±36). A 22 mm forward offset puts the pan drive beside the board, freeing the header space. The rear opening is 18 × 10 at Z14.5. Verify plug shoulder, insertion length and cable exit. Right flank vent slots and rear head grille provide openings for air and sound. |
| [PCB](../../hardware/v2/NOVA.kicad_pcb) | Centre (0,17). Rotate the KiCad top view 180° for rear USB. The 60 × 60 × 1.6 PCB sits at Z11, on four insulating posts at X±26 and Y−9 or +43. The underside budget is 8.6 including the IMU and buzzer. Top clearance is 19 before wires. The 0.6 rear board gap is tight. Compare actual plugs and low-profile headers. |
| [Pan saddle](../../mechanical/v2/pan_saddle.stl) | Z22–24.4. Opening 24 × 13.4 at (5.5,−22). Four posts at X−12.5 or +23.5, Y−27 or −17. The horn needs a retaining screw and load support. The Z34–39 gap is available for a thrust washer and low-profile horn. |
| [Beam](../../mechanical/v2/beam.stl), [left](../../mechanical/v2/left.stl), [right](../../mechanical/v2/right.stl), [idler](../../mechanical/v2/idler.stl) | 5 thick arms on a 90 × 5 × 20 beam. Tilt axis Y−22, Z86. Passive hollow Ø10 sleeve with Ø7 bore in Ø10.6 holes at left, captured by separate end retainers. At right the servo turns with the head. Attach its horn to the arm, pitch 14. Side gap 2 each. Verify horn thickness, sleeve retention, bearing friction and shaft alignment before fixing either side. |
| [Head](../../mechanical/v2/head.stl) and [front](../../mechanical/v2/mask.stl) | 86 × 64 × 50 R13. Rear posts at ±33, ±22 in the front plane. Keep the crown dielectric intact for an optional touch pad underneath. Dark mask with 25 × 14 aperture and 9 × 4 diffuser ports at ±25, −9. The OLED is cable-mounted because the PCB sits in the base. V1 board LEDs and touch copper stay in the base unless separate optics or remote sensors are developed. |
| [Upper](../../mechanical/v2/upper.stl), [lower](../../mechanical/v2/lower.stl) and [camera bridge](../../mechanical/v2/camera.stl) | Display bridges span 34 on centres at local heights ±11, with a 6 deep gauge space for a 28 square carrier. Camera bridge spans 18 at +22 with a 10 deep allowance and Ø9 optical port. Use insulating spacers. Measure the actual panel, camera board, flex, cone angle and lens protrusion. Avoid loading glass or trapping a flex cable. |
| [Optional plinth](../../mechanical/v2/cell_plinth.stl) | Adds 14 below Z0. Four posts at ±34, ±28, with strap slots for a **40 × 8 × 32 inert gauge**. The 3.6 spare height must also accommodate restraints. No cell is specified. The independent tray keeps the 15 mm header allowance clear. |

The antenna overhang on +X approaches the inner wall to about 6.5. Keep the enclosure uncoated and use insulating fasteners. Check the actual overhang, nearby headers, wiring, vent and any speaker magnet against [Espressif's layout guidance](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/pcb-layout-design.html). The radio and metal exclusion region still require review. Keep optional speaker hardware out of the antenna region.

## Travel and loading

The [SG90 analogue reference](https://towerpro.com.tw/product/sg90-analog/) lists a 23 × 12.2 × 29 mm package and 1.8 kgf·cm stall torque at 4.8 V. Its page also lists dimension A as 30.3. Check the supplied sample, ear spacing, cable exit, spline, shaft height, horn geometry and retention stack. The 27 pitch, 5.5 offset, Ø2.1 ear holes and saddle height are working hypotheses. A spacer or revised adapter may be required. Stall torque cannot establish continuous load capability.

- **Tilt** is limited to ±20° in the simulator. The conservative rectangular envelope leaves 42 − 32 cos(20°) − 25 sin(20°) = **3.38 mm** above the beam at full travel. This excludes proud glass, screws and wiring. The left link has a radial slot of radius 8.4, width 3.2, ±32°. Fit a smooth Ø2 pin in the head bore to engage it.
- **Pan** is limited to ±40°. The deck arc at R31 has width 4 and spans ±48°. A smooth Ø2 stop pin fitted downward from the beam must overlap the slot without touching internal hardware. For each slot nominal first contact is angle minus asin(1/R), approximately ±25.16° tilt and ±46.15° pan. These are last-resort travel stops. Check pin retention and material strength manually. Never drive against stops to calibrate.
- **Harness** enters the beam at R26 through the opposite arc. A sampled Ø6 circle fits throughout the software pan range. Strain-relieve the harness beside the beam, carry it along the outside of the left arm under a removable cover and through the sleeve. Allow service loops for both axes. Split larger bundles or use a separate loop for high-speed links. No wire fatigue, bend radius, pinch or camera signal integrity test has been run.
- **Loads** assume solid 1.24 g/cm³ plastic and 40 g added to the head, 8 g to the fork, 45 g to the base. Mesh volumes give 112.16 g moving head and 275.28 g total without plinth. A 10 mm head imbalance gives 0.112 kgf·cm static tilt torque. For a 65 mm upper radius, pan inertia torque is bounded in this mass model by m r² α = 0.00428 N·m at 400°/s². Add friction, gear losses, cable resistance, acceleration and shock before selection.
- **Tip estimate** uses assumed maximum mass heights 96, 70 and 20 and radial offsets 32, 22 and 8 for head, fork and base. With a continuous support perimeter inset by 5, the model gives centre height 56.95, support margin 20.54 and a static angle atan(20.54/56.95) ≈ 19.84°. Recalculate for real feet and actual parts. A touch, cable tug or impact can tip the device earlier.

## Build and service

From NOVA, run with Python, NumPy and SciPy. The scripts regenerate only the listed mechanical outputs and local translation intermediates.

```powershell
python mechanical/v2/build.py
python mechanical/v2/drawing.py
python mechanical/v2/verify_step.py D:/KiCad/bin/kicad-cli.exe
```

Edit dimensions in [model.py](../../mechanical/v2/model.py). The [mesh kernel](../../mechanical/v2/solid.py) and [STEP exporter](../../mechanical/v2/step.py) use the same planar loops, including transverse bores. The STEP has faceted planar surfaces. See the [faceted representation rules](https://steptools.com/docs/stp_aim/html/t_faceted_brep_shape_representation.html). Each STL retains its assembly coordinates. In a slicer, orient and place each separately. Compare the CAD projection with the Studio inspection view. The illustrated component heights are approximate.

1. Print pilot-hole, shaft, stop-pin, horn and port coupons first. Trial M2 polymer fasteners, Ø1.65 pilots and Ø2.4 clearances. Choose engagement and pilot diameter for the material. Allow for elephant foot, shrinkage and printer anisotropy. Start with a 0.4 nozzle, 0.2 layers and four perimeters as a process trial. Print the cups on their backs, plates flat, arms on their broad faces and idler upright. Support horizontal side apertures as needed.
2. Attach the optional empty plinth from above before mounting a dummy PCB. Fit insulating hardware, pass a disconnected USB plug through the rear, inspect the RF region and fit the pan saddle. Remove the deck independently to service the board.
3. Mechanically centre using unpowered dummy shafts. Attach the horn and beam with the cable in place. Assemble each arm through its lower pair of holes into the radial pilots. Fit the sleeve, retaining hardware, right horn and stop pins. Route the harness and fit separate strain relief.
4. Fit the display and optics to the removable face, then the face to the four rear posts. Hand-check the complete sweep without powered actuators. Measure neutral, contact angles and minimum clearance with cables, trim, caps and fasteners installed. Keep software endpoints inside the demonstrated range with margin. Inspect wear and repeat with representative loads.

**Combined model.** The [KiCad assembly](../../mechanical/v2/assembly.step) contains the faceted chassis and the [Rev B board](../../hardware/v2/NOVA.step). The geometry host introduces a common Z shift of +1.615. The assembly placements show chassis (0,0,1.615) and board (0,17,12.615) rotated 180° about Z, preserving the specified relative pose. U4 has no loaded body model. Reserve space for the IMU beneath the board and compare the final connector and buzzer heights with samples. The superseded shelf under the archive directory was removed from the active CAD model because it occupied the header space.

**Evidence scope.** The build checks paired edge direction, positive volume, nondegenerate triangles, board size and mount coordinates, USB centring, 401 tilt positions and 5,152 cable boundary points. The KiCad STEP translation used a temporary model host with its board body excluded. KiCad emitted denied settings registry warnings. The translated file contained 13 of 13 chassis solid definitions. A count does not prove exact surface transfer or interference freedom. Print fit, cable covers, sleeve retainers, spacers, lighting guides, acoustic chamber, seals, load-bearing horn interfaces and powered motion remain open.
