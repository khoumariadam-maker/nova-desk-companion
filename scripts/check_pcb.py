"""NOVA project PCB audit. Run with the Python supplied with KiCad 10."""
from pathlib import Path
import json,math
import pcbnew as p
from collections import Counter
root=Path(__file__).resolve().parents[1]
b=p.LoadBoard(str(root/'hardware/kicad/NOVA.kicad_pcb'))
b.BuildConnectivity()
m=json.loads((root/'simulator/board.js').read_text(encoding='utf8').split('=',1)[1].strip().rstrip(';'))
manifest=json.loads((root/'hardware/bom/parts.json').read_text(encoding='utf8'))
assert len(m['parts'])==len(manifest)==len(b.GetFootprints())
assert len(m['tracks'])+len(m['vias'])==len(b.GetTracks())
print('footprints / segments / vias / zones',len(m['parts']),len(m['tracks']),len(m['vias']),len(b.Zones()))
print('unique footprints',len(set(q['footprint'] for q in manifest)))
print('stack',p.ToMM(b.GetDesignSettings().GetBoardThickness()),'mm')
counts=Counter()
for part in manifest:
    f=b.FindFootprintByReference(part['ref'])
    assert f.GetValue()==part['value']
    actual={a.GetNumber():a.GetNetname() for a in f.Pads() if a.GetNumber()}
    assert set(actual)==set(part['pins']),part['ref']
    for pin,net in part['pins'].items():
        assert actual[pin]==net if net else actual[pin].startswith('unconnected-'),(part['ref'],pin,net,actual[pin])
        if net:counts[net]+=1
print('matched assigned pins',sum(counts.values()),'on nets',len(counts))
for n in sorted(counts):
    pads=[a for a in b.GetPads() if a.GetNetname()==n]
    c=b.GetConnectivity()
    reached=[i for i in c.GetConnectedItems(pads[0]) if i.GetClass()=='PAD']
    ts=[t for t in m['tracks'] if t['net']==n]
    print('%-10s %3d/%3d physical pads, %7.2f mm, widths %s mm'%(n,len(reached),len(pads),sum(math.hypot(t['x1']-t['x2'],t['y1']-t['y2']) for t in ts),sorted(set(t['width'] for t in ts))))
    assert len(reached)==len(pads),n
print('All named pad sets electrically joined in the PCB connectivity graph.')
