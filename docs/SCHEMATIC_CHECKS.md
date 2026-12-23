# Schematic verification record

## Scope

The schematic generator builds an A3 sheet and a local symbol library from [parts.json](../hardware/bom/parts.json). The manifest specifies physical pad numbers, net names and intentionally unused pins. The [schematic](../hardware/kicad/NOVA.kicad_sch) embeds the symbols. Standard footprints resolve via the KiCad 10 footprint directory and E1 uses the project-local NOVA library. The [CSV](../hardware/bom/NOVA.csv) contains 56 references. The 44 quantity-one rows count J2 as the display assembly including the header. Seven probe pads, four clearance holes and the touch electrode have zero purchase quantity.

## Executed commands and results

The following PowerShell commands were run in the NOVA directory on Windows. KiCad reported version 10.0.8. The sandbox blocked creating its HKCU registry key. After correcting the schematic issues below, it still read the project and generated the files. No global library configuration was changed.

```powershell
$k = 'D:/KiCad/bin/kicad-cli.exe'
$s = 'hardware/kicad/NOVA.kicad_sch'
& $k version
python scripts/schematic.py
& $k sch erc --severity-all -o hardware/previews/ERC.rpt $s
& $k sch export pdf -o hardware/previews/NOVA.pdf $s
& $k sch export svg -o hardware/previews/ $s
& $k sch export netlist --format kicadxml -o hardware/previews/NOVA.xml $s
python scripts/check_schematic.py
& $k sch export netlist -o hardware/previews/NOVA.net $s
python -c "import fitz; d=fitz.open('hardware/previews/NOVA.pdf');d[0].get_pixmap(matrix=fitz.Matrix(1.5,1.5)).save('hardware/previews/NOVA-schematic.png')"
```

**Editing note.** The generator rewrites the native schematic, symbol library, symbol table and CSV. Keep direct KiCad edits in a separate working copy or port those edits back into the generator and manifest before regenerating. ERC, netlist export and the comparison can also run directly on an edited schematic without rebuilding.

| Check | Result | Evidence |
|---|---|---|
| Native load and export | PASS | [PDF](../hardware/previews/NOVA.pdf), one A3 page, [SVG](../hardware/previews/NOVA.svg) parsed as XML, [raster review](../hardware/previews/NOVA-schematic.png) |
| KiCad ERC | PASS | [Final report](../hardware/previews/ERC.rpt) has zero errors and zero warnings at the configured severity levels. |
| Net extraction | PASS | [Native netlist](../hardware/previews/NOVA.net) and [XML](../hardware/previews/NOVA.xml), compared by [check_schematic.py](../scripts/check_schematic.py). 56 footprint assignments, 149 connected pins, 43 deliberate NC pins and 27 named nets matched. |
| Library pad identifiers | PASS | A Python check compared every reference's set of nonempty pad identifiers with the manifest. All 56 matched across 19 distinct footprints. Repeat with `python scripts/check_interfaces.py` from the project root using PyMuPDF and the installed KiCad 10 libraries. |
| Firmware constants | PASS | The same check read GPIO 4, 8, 9, 16, 17 and 7-bit addresses 0x3C, 0x68, 0x76 in [pins.h](../firmware/include/pins.h). |
| Pad dimensions, polarity, sourcing and assembly | UNVERIFIED | Matching library identifiers cannot establish vendor land pattern dimensions, solderability, enclosure fit or population polarity. Obtain drawings and a physical sample. |
| Circuit operation | UNVERIFIED | Review [power and signal margins](ELECTRICAL.md) before a current-limited bench test. |

## Iteration history and limitations

- The first generated file failed to load. Corrected the no-connect syntax and hidden properties for the selected schematic format. A second transient formatting error while updating the BME280 pin type also failed to load. Regenerated and repeated ERC and exports after the fix.
- The first readable ERC run reported 65 warnings and zero errors. The footprint table lacked the 55 standard reference mappings. Added project-specific KiCad 10 library entries. Nine off-grid diagnostics were addressed by placing C13, C14 and C15 on the connection grid. The remaining warning was the BME280 SDO connection to GND. With CSB hardwired high, SDO is the I²C address input. The custom symbol now models that specific use. The symbol must be revised if converted to SPI.
- The USB connector identifies one ground and one VBUS pad as external power sources. The fused +5V net includes a schematic-only power flag. U2 drives +3V3. These annotations describe intended supplies. No current capacity, protection or voltage regulation is implied by ERC.
- The report lists four ignored KiCad checks for single-use global labels, four-way joins, SPICE models and footprint-filter mismatch. No project-specific exclusions were added. The netlist comparison separately checks named connections and footprint assignments.
- The schematic and PCB use a common manifest. Agreement detects generation errors but can preserve a shared design error. Verify package pinouts against the [datasheet index](../hardware/datasheets/README.md), then inspect the actual layout and its separate DRC results.
