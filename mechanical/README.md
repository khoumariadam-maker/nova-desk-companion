# NOVA enclosure • fit study

![Exploded assembly](exploded.svg)

The [parametric Python model](case.py) and [OpenSCAD sections](NOVA.scad) use millimetres. Run `python mechanical/explode.py` from NOVA with NumPy and SciPy to regenerate the meshes, SCAD source and drawing from the construction profiles and the PCB export. The drawing simplifies bodies and omits screws, cradle and inserts. The browser enclosure is an industrial design visualization with a magnified face. The mechanical source defines the proposed physical dimensions.

## Stack and constraints

| Feature | Proposed geometry |
|---|---|
| Body | 80 wide × 68 high × 24 deep, corner R10. White nonconductive shell and optional 50 × 31 black nonmetallic front mask with cutouts |
| PCB | 60 × 60 × 1.6, corner R4. XY referenced from its upper left when viewing the face. Z increases toward the face from the outside rear surface |
| Tray | Floor 2.4. PCB rear at Z10, front at Z11.6. Rear device height budget 7.6. BME vents and sound holes face away from the display |
| Mount | Centers X4 or 56 and Y4 or 56. Ø4.7 bosses, Ø1.64 pilot, Ø2.4 bezel clearance. M2 holes in PCB. Pilot size and fastener choice require material trials |
| WROOM | Left antenna extends about 6.1 beyond board. Inner left wall at X−7.6 gives only 1.5 nominal lateral gap. Keep metal and conductive coatings clear. Check Espressif RF recommendations and actual tuning before freezing the enclosure |
| OLED | J2 row Y17. Reserve 28 × 28 centered at (30,30). Raise carrier underside at least 6 above board front to clear U1. Available height above that underside is 4.4 to the inside face. Window 25 × 14 |
| User inputs | Ø10.5 upper port at (30,7) for insulated capacitive overlay. Ø3.2 tool access at (13,51) and (47,51). Indicator light pipe at (47,56) |
| Cheeks | 8 × 3.6 apertures above (11,40) and (49,40). Fit translucent diffuser inserts with opaque surrounds |
| Cable | 16 wide bottom throat, X22–38, Z10–22. USB receptacle and overmold fit need real mating tests |
| Stand | Two freestanding slotted supports, 12 wide × 50 deep, 24.8 throat. Enclosure raised 23 above desk. Route a low-profile right-angle cable between them |

## Assembly sequence

1. Inspect the [tray](tray.stl), [bezel](bezel.stl) and [cradle](cradle.stl) in a slicer at 1:1. The tray prints rear down, the bezel face down, and the two cradle copies on their flat ends. Place each on the bed. The exports retain assembly Z offsets. Print test coupons for the pilot, display stack and USB throat first.
2. Fit a dummy board and a disconnected cable. Verify corner and antenna clearance. Check cable bend radius and support stability. Use two feet under the side edges with the slot opening upward. Allow for screw heads where the stand wraps around the body.
3. Bring up the board outside the case. Remove power before fitting it. Test the OLED standoffs, header height, glass and flex orientation. Keep the sensor vent and buzzer openings clear.
4. Add the black mask, diffusers and indicator guide. Cover the touch opening with a thin insulating film. The 12.4 mm board-to-surface gap needs a compliant electrode extension or a redesigned recess. Prototype with a short conductive foam column behind an uninterrupted dielectric, separated from other conductors. Check adhesion, insulation and touch baseline. Leave no accessible copper. Use insulated actuator pins for the recessed switches.
5. Place the PCB on the tray bosses, align J1, then lower the front cover. Evaluate four nonconductive M2 × 18 screws with about 4 mm engagement into suitably prepared pilots. Confirm thread suitability and torque on a coupon. Avoid stressing the PCB. Verify USB access, ventilation, RF, touch, audio and thermal behavior after closing.

These are fit prototypes. Overlay, gasket, diffusers, switch plungers, fasteners, cable and exact OLED carrier are separate sourcing decisions. The mesh script verifies paired directed edges and positive volume. Print quality, dimensions, optical performance, RF clearance, body temperature, drop resistance and assembly interference remain unverified.
