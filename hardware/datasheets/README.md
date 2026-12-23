# NOVA Rev A | Engineering references

These links point to manufacturer documents and identified mirrors. The released specifications for the actual lot and module take precedence. See the [electrical design](../../docs/ELECTRICAL.md) for the resulting design choices and open verification items.

| Reference | Document and evidence used |
|---|---|
| U1 | Espressif [ESP32-S3-WROOM-1 / 1U v1.8](https://documentation.espressif.com/esp32-s3-wroom-1_wroom-1u_datasheet_en.pdf), pin definitions, boot configuration, electrical characteristics and Tables 6-4 to 6-5. [Schematic checklist](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/schematic-checklist.html) covers EN, supply capacity, touch and USB. [Layout guidance](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/pcb-layout-design.html) covers antenna, touch and pair routing. |
| J1 | GCT [USB4105](https://gct.co/connector/usb4105), USB 2.0 horizontal Type-C receptacle. Texas Instruments [Type-C guide, sink-only ports](https://www.ti.com/lit/eb/slyy228/slyy228.pdf#page=54). USB-IF [Type-C release 2.0, §4.4.2](https://www.usb.org/sites/default/files/USB%20Type-C%20Spec%20R2.0%20-%20August%202019.pdf#page=141) documents possible high VBUS at light load. |
| F1 | Littelfuse [1206L series](https://www.littelfuse.com/assetdocs/resettable-ptcs-1206l-datasheet?assetguid=2b6a1515-d4ee-4c83-8bd4-152b4901b8f5) entries for 1206L075/16 and order code 1206L075/16WR. Check temperature derating and trip curves. |
| U2 | ST [LDL1117 DS12022 Rev 7](https://www.st.com/resource/en/datasheet/ldl1117.pdf), SOT223 tab and pins, thermal data, DC performance and §6 stability. |
| U3 | ST [USBLC6-2 DS4260](https://www.st.com/resource/en/datasheet/usblc6-2.pdf), SC6 top view and VBUS clamp. |
| U4 | InvenSense [PS-MPU-6000A-00 Rev 3.4 via MikroElektronika](https://download.mikroe.com/documents/datasheets/MPU_6050.pdf#page=21), §7.1 and §7.2. The MPU-6050 variant uses VLOGIC on pin 8. Keep RESV pads 19, 21 and 22 open for this revision. |
| U5 | Bosch Sensortec [BME280 data sheet Rev 1.24](https://www.bosch-sensortec.com/media/boschsensortec/downloads/datasheets/bst-bme280-ds002.pdf), §§6 and 7. The SDO strap selects the address in I²C mode. |
| J2 | Solomon Systech [SSD1306 Rev 1.1 via Adafruit](https://cdn-shop.adafruit.com/datasheets/SSD1306.pdf), I²C address, charge pump and logic supply limits. A **module** with its own panel supply, address selection and reset circuit is required. Verify its input range separately. [DFRobot DFR0650](https://wiki.dfrobot.com/dfr0650/) illustrates the hazard of assuming pin order. Its first pin is VCC, so it is incompatible with direct insertion. |
| R7, R8 | TI [I²C pull-up resistor calculation SLVA689A](https://www.ti.com/lit/an/slva689a/slva689a.pdf), eq. 5 and rise-time limits. |
| U6 | TI [SN74AHCT1G125 Rev P](https://www.ti.com/lit/ds/symlink/sn74ahct1g125.pdf), DBV pinout, TTL thresholds, output drive and supply range. |
| D1, D2 | Worldsemi [WS2812B via Adafruit](https://cdn-shop.adafruit.com/datasheets/WS2812B.pdf), PLCC4 pin order, GRB stream, logic thresholds and voltage limits. Verify exact revision before sourcing. |
| D3 | Kingbright [AP1608SGC](https://www.kingbrightusa.com/product.asp?catalog_name=LED&product_id=AP1608SGC), 0603 green indicator. Low-current brightness requires bench testing. |
| BZ1 | Murata [external-drive current calculation](https://www.murata.com/en-global/support/faqs/sound/sounder/char/sch0003), PKMCS0909E4000-R1 entry. 9 nF is a reference value. |
| SW1, SW2 | Omron [B3U series](https://components.omron.com/us-en/products/switches/B3U). Confirm 1000P actuator and solder height against any enclosure plunger. |

**Sourcing status.** No substitutions to the requested sensor families. The MPU-6050 is a legacy part. Qualify a traceable source before committing to it. Generic R/C entries specify selection constraints. Final part numbers need capacitance under DC bias, tolerance, lifecycle, price and stock review. No purchases or physical qualification took place.
