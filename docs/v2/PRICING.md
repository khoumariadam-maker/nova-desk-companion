# Buying NOVA in Algeria • 20 December 2026

Start with a USB development board and screen. Prove addressing, pin order, touch baselines and fault recovery before buying motors. A bench prototype avoids the cost of assembling a double-sided board with fine-pitch sensors. These are **cumulative module builds**, separate from the [custom carrier parts list](../../hardware/v2/NOVA.csv). A DevKit cannot plug into the U1 solder footprint.

| Build | Budget | Feature target and difficulty | Upgrade decision |
|---|---:|---|---|
| Lite | 5,150 DZD / $37.43 | Low complexity, breadboard. OLED personality, local interaction, touch, IMU and piezo. Verify 3.3 V logic and pin order. | Add one sensor at a time and measure bus rise time before extending wires. |
| Core | 14,300 DZD / $103.93 | Moderate electrical and high mechanical effort. Lite plus ambient light, distance, humidity, cheeks and pan/tilt development. Requires crimping, mounts and a protected external servo rail. | Characterize transients and interlocks before any powered movement. Prioritize a stable cable harness. |
| Pro | 24,100 DZD / $175.15 | High complexity, custom interface and power work. Core plus camera, audio and a future portable logic supply. Inference, runtime and power delivery require separate qualification. | Budget a second PCB spin after signal and thermal measurements. Keep motors on the external rail until a power redesign. |

## Per-unit shopping list

These figures are planning estimates. Linked prices are advertised examples retrieved on 20 December 2026. Stock, authenticity, model revision, seller claims and delivery remain unverified. Every unlinked cost is a provisional allowance. USD equivalents use the [Bank of Algeria commercial midpoint for 2 December 2026](https://www.bank-of-algeria.dz/stoodroa/2026/12/Cotation-cours-moyen-du-02.12.2026.pdf), 137.5966 DZD/USD, value 4 December. This historical conversion is for comparison only. Do not assume a bank or card will offer this rate.

| Added at | Item | Qty | DZD each | USD each | Alternative or check |
|---|---|---:|---:|---:|---|
| Lite | [S3 N16R8 DevKit](https://tikno.edutech.dz/products/esp32-s3-n16r8-dual-core-ai-devkit-type-c) | 1 | 2500 | 18.17 | DG1006 after pin check |
| Lite | [0.96″ SSD1306 I²C](https://digibox-dz.com/fr/products/DG0028/) | 1 | 1200 | 8.72 | Existing compatible panel |
| Lite | [GY-521 IMU](https://tikno.edutech.dz/products/mpu6050-gy-521-gyroscope-accelerometre-a-3-axes) | 1 | 1000 | 7.27 | Qualified MPU-6050 module |
| Lite | Touch foil, piezo, R/C, wiring (est.) | 1 | 450 | 3.27 | Use lab stock |
| Core | [SG90 positional analog](https://tikno.edutech.dz/products/mini-servomoteur-sg90-180-degres) | 2 | 750 | 5.45 | Buy traceable samples |
| Core | Motor supply, inhibit and protection (est.) | 1 | 2300 | 16.72 | Qualified lab fixture |
| Core | VL53L1X ToF carrier (est.) | 1 | 1600 | 11.63 | VL53L0X with new driver |
| Core | BME280 carrier (est.) | 1 | 1200 | 8.72 | Omit climate |
| Core | BH1750 light sensor (est.) | 1 | 450 | 3.27 | Omit light |
| Core | Cheek pair, shifter and decoupling (est.) | 1 | 600 | 4.36 | Omit LEDs |
| Core | Printed parts and fasteners (est.) | 1 | 1500 | 10.90 | Simple bench stand |
| Pro | OV2640 adapter and flex (est.) | 1 | 1800 | 13.08 | Integrated camera dev board |
| Pro | I²S MEMS microphone module (est.) | 1 | 800 | 5.81 | Defer audio input |
| Pro | MAX98357A module and speaker (est.) | 1 | 1200 | 8.72 | Retain piezo |
| Pro | Protected 1S pack, NTC, gauge (est.) | 1 | 2500 | 18.17 | Tethered only |
| Pro | Power path, boost and isolation (est.) | 1 | 3500 | 25.44 | Tethered only |

The [second N16R8 listing at 2,700 DZD](https://digibox-dz.com/fr/products/DG1006/) is a sourcing lead. Verify form factor, native USB, RGB occupancy on GPIO48/38, pin access and actual flash markings. The Tikno offer excludes header soldering. Check the SSD1306 module address, GND-first order or wire individually. The GY-521 listing does not establish pull-up voltage or IMU authenticity. Do not substitute continuous-rotation servos. The advertised 180° travel is unqualified.

The totals assume access to a bench supply, USB data cable, basic tools and local pickup. No shipping, duties, batteries shipped by air, calibration fixtures, labor, PCB, stencil, assembly, adapter development or scrap costs are included. For planning only, add one 800 DZD domestic parcel and a 20% variation allowance on the parts subtotal. This gives 6,980 / 17,960 / 29,720 DZD respectively. Obtain actual destination-specific quotes. Do not order lithium cells before protection, pack provenance, delivery rules and enclosure fit are reviewed.

## Cost control

Reusing the display and USB cable cuts Lite by 1,200 DZD if the screen is compatible. Moving from Lite to Core adds 9,150 DZD. Most of the Pro increment goes to the proposed power system, so keeping a tethered Core and evaluating audio first limits financial risk. [The Studio price data](../../hardware/v2/cost.js) carries unit values, quantities, alternatives, linked listings and estimate flags.
