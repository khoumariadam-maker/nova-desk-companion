"""Cross-check the native CLI output inventory against the KiCad job and BOM."""
import json,csv,xml.etree.ElementTree as ET
from pathlib import Path
from collections import Counter
root=Path(__file__).resolve().parents[1]/'hardware'
fab=root/'manufacturing/DRAFT'
job=json.loads((fab/'NOVA-job.gbrjob').read_text())
assert job['GeneralSpecs']['LayerNumber']==2 and len(job['FilesAttributes'])==9
for f in job['FilesAttributes']:
    name=f['Path']
    assert (fab/name).read_text().strip().endswith('M02*')
print('9 Gerbers referenced in job and terminated with M02')
for kind in ['PTH','NPTH']:
    lines=(fab/f'NOVA-{kind}.drl').read_text().splitlines()
    assert lines[0]=='M48' and lines[-1]=='M30' and 'METRIC' in lines
    print(kind,sum(x.startswith('X') for x in lines),'drill coordinate records')
manifest={q['ref']:q for q in json.loads((root/'bom/parts.json').read_text(encoding='utf8'))}
items=list(csv.DictReader((fab/'placement.csv').open()))
for item in items:
    assert item['Package']==manifest[item['Ref']]['footprint'].split(':')[1]
    assert 100<float(item['PosX'])<160 and -130<float(item['PosY'])<-70
assert len(set(i['Ref'] for i in items))==len(items)
print('Placement refs and packages cross-checked',dict(Counter(i['Side'] for i in items)))
print('Outside SMD CSV',sorted(set(manifest)-set(i['Ref'] for i in items)))
plots=list((root/'previews').glob('pcb*.svg'))
assert len(plots)==6
for f in plots:
    assert ET.parse(f).getroot().tag.endswith('svg')
print('6 PCB SVG plots are valid XML')
