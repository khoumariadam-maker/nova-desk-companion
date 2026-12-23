"""Inspect local references and CAM output structure. Does not establish DFM."""
from pathlib import Path
import csv,re,json,hashlib,xml.etree.ElementTree as ET
root=Path(__file__).resolve().parents[1]
hw=root/'hardware'
board=hw/'kicad/NOVA.kicad_pcb'
draft=hw/'manufacturing/DRAFT'
hashes=(root/'docs/review-inputs.txt').read_text(encoding='utf8')
for ext in ('sch','pcb','pro'):
    f=hw/'kicad'/('NOVA.kicad_'+ext)
    assert hashlib.sha256(f.read_bytes()).hexdigest()+'  '+f.name in hashes, f
print('Checked board, schematic and project against DRC input hashes')
for face in ['top','bottom']:
    image=hw/'previews'/('pcb-A-'+face+'.png')
    assert image.read_bytes().startswith(b'\x89PNG') and image.stat().st_mtime>=board.stat().st_mtime
manifest=json.loads((hw/'bom/parts.json').read_text(encoding='utf8'))
refs={p['ref'] for p in manifest}
job=json.loads((draft/'NOVA-job.gbrjob').read_text(encoding='utf8'))
assert job['GeneralSpecs']['LayerNumber']==2
assert {p.name for p in draft.glob('*.gbr')}=={d['Path'] for d in job['FilesAttributes']}
for f in draft.glob('*.gbr'):
    assert f.stat().st_mtime>=board.stat().st_mtime,f
    assert f.read_text().rstrip().endswith('M02*'),f
for name in ['NPTH','PTH']:
    f=draft/f'NOVA-{name}.drl'
    assert f.stat().st_mtime>=board.stat().st_mtime,f
    assert f.read_text().rstrip().endswith('M30')
rows=list(csv.DictReader((draft/'placement.csv').open()))
placed={row['Ref'] for row in rows}
assert len(placed)==len(rows)>0 and placed<=refs
print(len(job['FilesAttributes']),'Gerbers in job and on disk. Both drills terminated.')
print(len(rows),'unique placement references. Excluded:',sorted(refs-placed))
for file in list((hw/'previews').glob('*.svg'))+[root/'mechanical/exploded.svg',root/'firmware/test/frames.svg']:
    assert ET.parse(file).getroot().tag.endswith('svg')
print('Parsed exported drawings, exploded view and firmware SVG')
missing=[]
links=0
for md in root.rglob('*.md'):
    if '.pio' in md.parts:continue
    for target in re.findall(r'\]\(([^)]+)\)',md.read_text(encoding='utf8')):
        if target.startswith(('https:','http:','#')):continue
        links+=1
        if not (md.parent/target.split('#')[0]).exists():missing.append((str(md),target))
assert not missing,missing
print('Resolved',links,'local Markdown links')
