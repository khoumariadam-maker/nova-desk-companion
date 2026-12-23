"""Additional NOVA design checks. Run from the NOVA root with Python and PyMuPDF."""
import os, csv,json,re
import xml.etree.ElementTree as ET
from pathlib import Path
import pymupdf
p=Path('hardware/previews')
for fn in ('docs/system.svg','docs/functions.svg','hardware/previews/NOVA.svg'):
 print(fn,ET.parse(fn).getroot().get('viewBox'))
print('PDF sheets',len(pymupdf.open(p/'NOVA.pdf')))
print((p/'ERC.rpt').read_text())
bom=list(csv.DictReader(open('hardware/bom/NOVA.csv')))
print(len(bom),'rows',sum(int(c['qty']) for c in bom),'populated')
f=Path(os.environ.get('KICAD10_FOOTPRINT_DIR','D:/KiCad/share/kicad/footprints'))
parts=json.loads(Path('hardware/bom/parts.json').read_text())
for c in parts:
 lib,fp=c['footprint'].split(':')
 root=Path('hardware/kicad') if lib=='NOVA' else f
 a=(root/(lib+'.pretty')/(fp+'.kicad_mod')).read_text(encoding='utf8')
 pads=set(re.findall(r'\(pad\s+"([^"]+)"',a))
 assert set(c['pins'])==pads,(c['ref'],pads,set(c['pins']))
print('Pad-name sets match all footprints,',len(set(c['footprint'] for c in parts)),'unique')
n=Path('firmware/include/pins.h').read_text()
for key,value in [('touchPad',4),('sda',8),('scl',9),('data',16),('piezo',17),('oled',0x3c),('imu',0x68),('environment',0x76)]:
 assert int(re.search(r'\b'+key+r'\s*=\s*([0-9A-Fa-fx]+)',n).group(1),0)==value,key
print('Firmware pin and address constants agree.')
