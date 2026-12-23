"""Cross-check the saved board, simulator, schematic, candidate pin map and exports."""
from pathlib import Path
import csv, json, math, re, hashlib, xml.etree.ElementTree as ET
import pcbnew as p

root=Path(__file__).resolve().parents[2]
out=root/'hardware/v2'
review=(out/'review.txt').read_text(encoding='utf8')
for name in ['NOVA.kicad_sch','NOVA.kicad_pro','NOVA.kicad_pcb','NOVA.kicad_sym','sym-lib-table']:
    assert hashlib.sha256((out/name).read_bytes()).hexdigest()+'  '+name in review,name
assert 'Found 0 schematic parity issues' in review
assert 'Errors 0  Warnings 0' in (out/'erc.rpt').read_text()
drc=(out/'drc.rpt').read_text()
assert 'Found 0 unconnected pads' in drc and '; error' not in drc
board=p.LoadBoard(str(out/'NOVA.kicad_pcb'))
board.BuildConnectivity()
model=json.loads((out/'board.js').read_text(encoding='utf8').split('=',1)[1].strip().rstrip(';'))
parts={d['ref']:d for d in json.loads((out/'parts.json').read_text())}
assert set(parts)=={d['ref'] for d in model['parts']}=={f.GetReference() for f in board.GetFootprints()}
assert len(model['tracks'])+len(model['vias'])==len(board.GetTracks())
nets=ET.parse(out/'NOVA.xml').findall('nets/net')
sn={(i.get('ref'),i.get('pin')):net.get('name') for net in nets for i in net.findall('node')}
def pos(point):
    return (round(p.ToMM(point.x)-100,5),round(p.ToMM(point.y)-70,5))
def line(n,side,w,a,b):
    return n,side,round(w,5),*sorted([a,b])
native_tracks=[]
native_vias=[]
for t in board.GetTracks():
    if isinstance(t,p.PCB_VIA):
        native_vias.append((t.GetNetname(),pos(t.GetPosition()),p.ToMM(t.GetWidth(p.F_Cu))))
    else:
        native_tracks.append(line(t.GetNetname(),'F' if t.GetLayer()==p.F_Cu else 'B',p.ToMM(t.GetWidth()),pos(t.GetStart()),pos(t.GetEnd())))
assert sorted(native_tracks)==sorted(line(t['net'],t['side'],t['width'],(t['x1'],t['y1']),(t['x2'],t['y2'])) for t in model['tracks'])
assert sorted(native_vias)==sorted((t['net'],(t['x'],t['y']),t['d']) for t in model['vias'])
assigned=0
for part in model['parts']:
    ref=part['ref']
    f=board.FindFootprintByReference(ref)
    assert f.GetValue()==part['value']==parts[ref]['value']
    if ref in ('J2','J3','J4','J5','J6','J7','J8'):
        pitch,drill=(1.27,.65) if ref in ('J3','J4','J5') else (2.54,1)
        sites=sorted(f.Pads(),key=lambda a:int(a.GetNumber()))
        for a in sites: assert math.isclose(p.ToMM(a.GetDrillSize().x),drill),ref
        for a,b in zip(sites,sites[1:]): assert math.isclose(math.dist(pos(a.GetPosition()),pos(b.GetPosition())),pitch),ref
    actual={a.GetNumber():a.GetNetname() for a in f.Pads() if a.GetNumber()}
    exported={a['number']:a['net'] for a in part['pads'] if a['number']}
    assert actual==exported and set(actual)==set(part['pins']),ref
    for pin,name in part['pins'].items():
        if name:
            assert name==parts[ref]['pins'][pin]==actual[pin]==sn[ref,pin],(ref,pin)
            assigned+=1
        else: assert actual[pin].startswith('unconnected-')
pins=(root/'firmware/include/pins.h').read_text()
u=parts['U1']['pins']
gpio={'pan':5,'tilt':6,'bclk':7,'ws':8,'audioIn':11,'audioOut':23,'pclk':32,'href':33,'vsync':34,'xclk':35,'cameraScl':38,'cameraSda':39}
mapping={i:int(name[2:].split('/')[0]) for i,name in enumerate('GND 3V3 EN IO4 IO5 IO6 IO7 IO15 IO16 IO17 IO18 IO8 IO19 IO20 IO3 IO46 IO9 IO10 IO11 IO12 IO13 IO14 IO21 IO47 IO48 IO45 IO0 IO35 IO36 IO37 IO38 IO39 IO40 IO41 IO42 RXD0 TXD0 IO2 IO1'.split(),1) if name.startswith('IO')}
for key,pad in gpio.items():
    expected=dict(audioIn='MIC_DATA',audioOut='AMP_DATA',cameraScl='SIOC',cameraSda='SIOD').get(key,key.upper())
    assert u[str(pad)]==expected,(pad,key)
    assert mapping[pad]==int(re.search(r'\b'+key+r'\s*=\s*(\d+)',pins)[1]),key
dvp=[int(x) for x in re.search(r'dvp\[8\]\s*=\s*\{(.*?)\}',pins)[1].split(',')]
for i,g in enumerate(dvp): assert g==mapping[int(next(k for k,v in u.items() if v=='D'+str(i)))]
assert len(set(dvp+[mapping[k] for k in gpio.values()]))==20
assert all(u[str(k)] is None for k in (15,16,26,28,29,30))
names=sorted({n for d in parts.values() for n in d['pins'].values() if n})
lines=[f"{len(parts)} refs, {len({a['footprint'] for a in parts.values()})} patterns, {assigned} assigned pins on {len(names)} named nets",
       f"{len(model['tracks'])} segments, {len(model['vias'])} vias, {len(board.Zones())} zones, thickness {p.ToMM(board.GetDesignSettings().GetBoardThickness())} mm",
       '20 unique extension GPIO candidates agree with firmware. Octal and unused straps NC.',
       'Net | connected pads | summed length mm | track widths mm | via count']
for name in names:
    pads=[a for f in board.GetFootprints() for a in f.Pads() if a.GetNetname()==name]
    reached=[i for i in board.GetConnectivity().GetConnectedItems(pads[0]) if i.GetClass()=='PAD']
    assert len(reached)==len(pads),name
    tracks=[t for t in model['tracks'] if t['net']==name]
    total=sum(math.hypot(t['x1']-t['x2'],t['y1']-t['y2']) for t in tracks)
    lines.append(f"{name} | {len(pads)} | {total:.2f} | {sorted(set(t['width'] for t in tracks))} | {sum(v['net']==name for v in model['vias'])}")
lines.append('Hashes match DRC inputs. Header pitches and drills verified against library geometry. Studio tracks and vias agree with native layout to 0.00001 mm.')
lines.append('All named pad sets joined in KiCad connectivity graph.')
plots=out/'DRAFT'
job=json.loads((plots/'NOVA-job.gbrjob').read_text())
assert job['GeneralSpecs']['LayerNumber']==2
assert set(a['Path'] for a in job['FilesAttributes'])==set(f.name for f in plots.glob('*.gbr'))
gerbers=list(plots.glob('*.gbr'))
drills=list(plots.glob('*.drl'))
assert len(gerbers)==9 and all(f.read_bytes().strip().endswith(b'M02*') for f in gerbers)
assert len(drills)==2 and all(f.read_bytes().strip().endswith(b'M30') for f in drills)
with (plots/'placement.csv').open() as f: pos=list(csv.DictReader(f))
assert len(pos)==len(set(a['Ref'] for a in pos)) and all(a['Ref'] in parts for a in pos)
for f in out.glob('*.svg'): ET.parse(f)
assert (out/'NOVA.step').read_bytes().strip().endswith(b'END-ISO-10303-21;')
lines.append(f"9 Gerbers and 2 drills terminated, {len(pos)} unique placement references, SVG XML parsed and STEP terminated.")
(out/'audit.txt').write_text('\n'.join(lines)+'\n')
print('\n'.join(lines[:3]+lines[-2:]))
