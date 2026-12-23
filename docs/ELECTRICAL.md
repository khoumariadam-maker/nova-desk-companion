# NOVA / Rev A electrical design

**Bench prototype only.** Review the [source documents](../hardware/datasheets/README.md), [native schematic](../hardware/kicad/NOVA.kicad_sch), [A3 PDF](../hardware/previews/NOVA.pdf), [per-reference BOM](../hardware/bom/NOVA.csv) and [verification record](SCHEMATIC_CHECKS.md) together. The numbers below are design calculations unless a data sheet is explicitly cited. No physical pins, startup margins, environmental measurements or USB compliance have been verified.

![Power domains, interfaces and principal components](system.svg)

## System and communication

The ESP32-S3-WROOM-1-N8 integrates flash, crystal, antenna and RF matching. It offers native USB Serial/JTAG and touch detection without additional bridge or touch ICs. U1 uses one I²C controller for all three clients. The high-rate display traffic and inertial sample reads share the same bus. Input processing and animation are separated from device access so a missing sensor can be reported and ignored.

![Functional paths from sensors to the emotion engine and outputs](functions.svg)

### Candidate pin assignments

Module pad numbers differ from GPIO numbers. Check these against [pins.h](../firmware/include/pins.h) and perform continuity tests before powering any assembly.

| GPIO / function | U1 pad | Net or destination | Design decision |
|---|---:|---|---|
| 4 / TOUCH4 | 4 | TOUCH → R9 → PAD → E1 | Capacitive input, no digital pull |
| 8 | 12 | SDA | I²C data, 3.3 V open drain |
| 9 | 17 | SCL | I²C clock, 3.3 V open drain |
| 16 | 9 | RGB | RMT output to U6 |
| 17 | 10 | PIEZO | LEDC PWM output to R12 |
| 19 | 13 | ESP_D− → R3 → USB_D− | USB negative |
| 20 | 14 | ESP_D+ → R4 → USB_D+ | USB positive |
| 43 / 44 | 37 / 36 | TXD0 / RXD0 | TP5 / TP4, optional 3.3 V serial |
| 0 | 27 | BOOT | SW2 grounds during reset for ROM download |
| EN | 3 | EN | SW1 reset, R5 pull-up, C5 delay |
| Supply / ground | 2 / 1,40,41 | +3V3 / GND | Pad 41 grounds the exposed pad |

GPIO0, GPIO3, GPIO45 and GPIO46 are straps. Only GPIO0 is actively used. GPIO46 must remain low at reset for joint download mode, with its internal bias left intact. Leave the other straps unloaded. The design avoids GPIO35–37 so a module variant using octal memory cannot create an I/O collision, but swapping the module would still require firmware and footprint review. R5 × C5 = 10 kΩ × 1 µF = 10 ms nominal. An ideal step reaches 75% of the final rail after 13.86 ms. Test slow ramps and rapid unplug/replug. R6 pulls GPIO0 high with 10 kΩ and has no intentional delay capacitor.

### I²C clients

| 7-bit address | Client | Address hardware and local bypass |
|---|---|---|
| 0x3C | J2 SSD1306 module | SA0 low on purchased module, C15 100 nF |
| 0x68 | U4 MPU-6050 | AD0 low, VLOGIC = VDD. C6 100 nF at VDD, C7 10 nF at VLOGIC, C8 100 nF at REGOUT, C9 2.2 nF / 50 V at CPOUT. CLKIN and FSYNC low, interrupt unused. |
| 0x76 | U5 BME280 | CSB high, SDO low. Separate C10 and C11 100 nF at VDD and VDDIO. Keep the vent open and away from hot air. |

U4 accepts 2.375–3.46 V and U5 accepts 1.71–3.6 V on VDD and 1.2–3.6 V on VDDIO. A nominal 3.3 V rail is suitable. Check actual regulation, drop and transient overshoot against the narrowest limit. J2 requires a complete 3.3 V capable module in **GND, VCC, SCL, SDA** order on a 2.54 mm pitch. Its reset, charge pump, bus pull-ups, supply tolerance and mechanical drawing remain vendor-dependent. The bare SSD1306 logic supply recommendation tops out at 3.3 V. Require an assembled module whose input and logic tolerate the actual upper rail. Do not fit a VCC-first board directly.

At 400 kHz the 300 ns rise-time target gives Cbus ≤ 300 ns / (0.8473 × 2.2 kΩ) ≈ 161 pF nominal using [TI SLVA689A](https://www.ti.com/lit/an/slva689a/slva689a.pdf). At 100 pF, expect 186 ns. Each of R7 and R8 draws 1.32 mA at VOL = 0.4 V. With 4.7 kΩ module pulls in parallel the equivalent is 1.50 kΩ, or 1.93 mA per low line. Confirm actual pull-ups and sink capability, scope TP6/TP7 and change R7/R8 if needed. A 1024-byte framebuffer occupies at least 23.04 ms at 400 kHz including ACK bits. Sixteen 64-byte transactions with address and control bytes alone consume 23.76 ms before command overhead. Allow IMU traffic and retry time.

## USB, protection and power

J1 is a sink. Each CC pin has a separate 5.1 kΩ 1% Rd to ground. Both copies of D+ and both copies of D− are joined. SBU stays open. U3 protects the data pair and references raw VBUS and ground. Shell bonds to board ground. R3/R4 are 22 Ω starting values per [Espressif](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/schematic-checklist.html). The design omits optional shunt capacitor pads. Verify equal-length routing, ground continuity and the manufacturer's 90 Ω ±10% pair impedance target with a fabricator stackup and measurements. DRC alone cannot do this.

**Use only a characterized, current-limited 5.0 V source** with 1 A capacity, 4.75–5.15 V at J1 and at least 4.5 V at TP3 under load. Use a source that authorizes the intended current. There is no PD, advertised-current detector, reverse-feed prevention, CC transient clamp or active inrush limiting. The [Type-C specification](https://www.usb.org/sites/default/files/USB%20Type-C%20Spec%20R2.0%20-%20August%202019.pdf#page=141) allows up to 5.5 V under some conditions. The selected legacy [WS2812B sheet](https://cdn-shop.adafruit.com/datasheets/WS2812B.pdf) lists 5.3 V as the absolute ceiling. Validate power on a controlled fixture before connecting a computer. Qualify a wider-range LED revision or add supply conditioning before general USB use. Do not inject voltage through test pads while USB is attached.

F1 is a resettable fault protector. The [1206L075/16](https://www.littelfuse.com/assetdocs/resettable-ptcs-1206l-datasheet?assetguid=2b6a1515-d4ee-4c83-8bd4-152b4901b8f5) hold rating is 750 mA at room temperature and drops with temperature. It is too slow to enforce a USB current contract. At 0.54 A, using 0.29 Ω post-trip resistance as a screening assumption gives 157 mV of drop and 85 mW. Check warm operation, cable drop and restart.

U2 is the ceramic-compatible LDL1117S33R. Pin 2 and the tab are both +3V3. Do not replace it with a generic 1117 without checking stability. C1 is 2.2 µF at input and C2 is 10 µF at output, allowing for bias derating toward the [ST reference](https://www.st.com/resource/en/datasheet/ldl1117.pdf) 1 µF / 4.7 µF combination. Select exact capacitors against ST's capacitance and ESR curves. C3 and C4 add 10 µF and 100 nF at U1. Nominal direct 5 V bypass is 2.5 µF including C12–C14. The downstream 3.3 V capacitance also consumes startup charge. Scope inrush and VBUS sag. Evaluate a slew-controlled load switch if the measured profile fails USB limits.

### Power budget in mA

These are sizing allowances, **not measured currents**. The active column assumes no radio and dim pixels. The stress column combines simultaneous load allowances with an example 355 mA Wi-Fi TX peak from [Espressif Table 6-4](https://documentation.espressif.com/esp32-s3-wroom-1_wroom-1u_datasheet_en.pdf#page=28). It is a design scenario, not a guaranteed worst case.

| Branch | Active | Stress |
|---|---:|---:|
| U1 | 80 | 355 |
| J2 display module | 25 | 40 |
| U4 + U5 | 5 | 6 |
| Bus pulls, D3, bias and sound | 6 | 9 |
| **3.3 V subtotal** | **116** | **410** |
| U2 quiescent and U6 buffer allowance | 2 | 3 |
| D1 + D2 incl. overhead | 18 | 124 |
| **USB input** | **136** | **537** |
| **At 5.0 V** | **0.68 W** | **2.69 W** |

U2 is rated for 1.2 A under adequate cooling. Allocate at least 500 mA rail capability for U1 per Espressif, plus 55 mA for peripherals. The 537 mA stress case already exceeds a 500 mA port budget. The firmware limits each LED code to one eighth. PWM peaks, early boot and hot plug still require measurement. At nominal input U2 dissipates approximately 0.197 W active and 0.697 W under sustained stress. Using the data sheet's 120 °C/W junction-to-ambient estimate gives 24 °C and 84 °C rise. At 40 °C ambient the latter approaches 124 °C before tolerance. Avoid sustained high-load operation. Measure junction margin and BME280 temperature error in the assembled housing. Revisit a buck converter before enabling sustained radio loads.

### PCB sizing check

For a 50 mm power run, nominal 35 µm copper, 20 °C copper resistivity 1.72 × 10⁻⁸ Ω·m and 0.55 A, a 50 mV one-way drop budget gives minimum width ρLI/(tΔV) ≈ 0.270 mm. A 0.55 mm trunk gives 24.6 mV and 13.5 mW. A 0.18 mm neck 3 mm long adds 4.5 mV. Review actual shared path lengths, branch currents, vias, plating, returns and thermal rise separately. The nominal design rules allow 0.15 mm signals. U1 footprint thermal drills require 0.20 mm and J1 mounting geometry requires 0.19 mm hole-to-copper clearance. Confirm fab capabilities and antenna clearance inside the case. Espressif recommends at least 15 mm clearance in all directions in the final product.

## Expression hardware and test access

- **Cheeks.** U6 uses 5 V TTL-compatible inputs. At 3.3 V, U1's high-impedance-load VOH floor of 2.64 V exceeds 2.0 V VIH. The legacy LED's 0.7 × VDD threshold is 3.5 V at 5.0 V, so direct 3.3 V drive has inadequate margin. The [TI buffer](https://www.ti.com/lit/ds/symlink/sn74ahct1g125.pdf) offers 4.4 V minimum at 4.5 V and 50 µA source load. OE is grounded. R10 100 kΩ biases the input low in reset. R11 100 Ω damps edges. C12–C14 bypass U6, D1 and D2 individually. Check GRB order and reset timing on the chosen lot.
- **Sound.** GPIO17 drives a passive PKMCS0909E4000-R1 through R12 330 Ω. A full 3.3 V transition into a discharged transducer is initially limited to 10 mA. With [Murata's 9 nF reference](https://www.murata.com/en-global/support/faqs/sound/sounder/char/sch0003), RC ≈ 3 µs. Absolute charge flow at 4 kHz is approximately 2CVf = 0.24 mA. R13 100 kΩ gives a 0.9 ms release constant. Lower notes may be quiet away from resonance. Never fit a magnetic buzzer to this output.
- **Touch.** E1 is an insulated electrode. R9 uses Espressif's preferred 510 Ω. Calibrate through the finished cover with USB active and pixels switching. Keep metal, fasteners, antenna and switching traces clear. Verify baseline drift, contamination and false taps.
- **Power indicator.** R14 1 kΩ limits D3. With a provisional 2.1 V green LED drop, current is about 1.2 mA. Verify brightness and polarity with the actual part.
- **Probes.** TP1 GND, TP2 +3V3, TP3 fused +5V, TP4 RXD0, TP5 TXD0, TP6 SDA, TP7 SCL. Connect a high-impedance scope ground first. Use a 3.3 V UART adapter, cross TX/RX and leave its power pin disconnected.
