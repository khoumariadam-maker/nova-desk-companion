"""Apply schematic BOM fields and check GND continuity using the KiCad API."""
from pathlib import Path
import pcbnew as p
import json
root=Path(__file__).resolve().parents[1]
out=root/'hardware/kicad/NOVA.kicad_pcb'
b=p.LoadBoard(str(out))
js=root/'simulator/board.js'
model=json.loads(js.read_text(encoding='utf8').split('=',1)[1].strip().rstrip(';'))
for d in model['parts']:
    ref=d['ref']
    f=b.FindFootprintByReference(ref)
    f.SetField('MPN',d['mpn'] or '-')
    field=f.GetField('MPN')
    field.SetText(d['mpn'] or '')
    field.SetVisible(False)
    field.SetPosition(f.GetPosition())
    f.SetField('Datasheet',d['url'] or '')
    f.SetField('Description',d['description'])
    if ref=='E1':
        f.SetExcludedFromBOM(True)

def inspect():
    b.BuildConnectivity()
    c=b.GetConnectivity()
    print('Ground pad connectivity')
    for a in b.GetPads():
        if a.GetNetname()=='GND' and len(c.GetConnectedItems(a))<50:
            print(a.GetParentFootprint().GetReference(),a.GetNumber(),len(c.GetConnectedItems(a)))
inspect()
# Only the ESD clamp's bias stub takes the narrow neck next to its return via.
for segment in b.GetTracks():
    if segment.GetNetname()=='VBUS' and segment.GetLayer()==p.F_Cu and type(segment)==p.PCB_TRACK and p.ToMM(segment.GetStart().y)<119.1:
        segment.SetWidth(p.FromMM(.2))
for segment in model['tracks']:
    if segment['net']=='VBUS' and segment['side']=='F' and segment['y1']<49.1:
        segment['width']=.2
# Stitch local ground islands where the poured returns are cut off by signals.
repair=[]
for a in b.GetPads():
    if a.GetNetname()!='GND' or len(b.GetConnectivity().GetConnectedItems(a))>=50:continue
    ref=a.GetParentFootprint().GetReference()
    key=(ref,a.GetNumber())
    target={('U3','2'):(29.62,49.1),('U6','3'):(20.55,28.75)}.get(key)
    if target is None:
        continue
    x,y=target
    pos=p.VECTOR2I(p.FromMM(x+100),p.FromMM(y+70))
    via=p.PCB_VIA(b)
    via.SetPosition(pos)
    via.SetWidth(p.FromMM(.6))
    via.SetDrill(p.FromMM(.3))
    via.SetNet(a.GetNet())
    b.Add(via)
    model['vias'].append(dict(x=x,y=y,d=.6,net='GND'))
    tr=p.PCB_TRACK(b)
    tr.SetStart(a.GetPosition())
    tr.SetEnd(pos)
    tr.SetLayer(a.GetLayer())
    tr.SetWidth(p.FromMM(.20))
    tr.SetNet(a.GetNet())
    b.Add(tr)
    px,py=p.ToMM(a.GetPosition())
    model['tracks'].append(dict(x1=round(px-100,5),y1=round(py-70,5),x2=x,y2=y,width=.20,net='GND',side='F' if a.GetLayer()==p.F_Cu else 'B'))
    repair.append(key)
if repair:
    print('Stitched',repair)
    b.BuildConnectivity()
    filler=p.ZONE_FILLER(b)
    assert filler.Fill(b.Zones())
    js.write_text('window.BOARD='+json.dumps(model,separators=(',',':'))+';\n',encoding='utf8')
    inspect()
from routing import Router,index,xyz
from math import hypot
R=Router()
R.novias=[(37,25,4.5,4.5)]
for d in model['parts']:
    for pad in d['pads']:
        for l in ([0,1] if pad['both'] else ['FB'.index(d['side'])]):
            R.obstacles.append((pad['net'],l,pad['x'],pad['y'],pad['w'],pad['h']))
for tr in model['tracks']:
    R.tracks.append((tr['net'],'FB'.index(tr['side']),tr['width'],[(tr['x1'],tr['y1']),(tr['x2'],tr['y2'])]))
targets=[]
for v in model['vias']:
    R.vias.append((v['net'],v['x'],v['y']))
    if v['net']=='GND':
        targets.append((v['x'],v['y']))
nv,nt=len(R.vias),len(R.tracks)
for r,pad in [('R10','2'),('U4','9')]:
    a=b.FindFootprintByReference(r).FindPadByNumber(pad)
    if len(b.GetConnectivity().GetConnectedItems(a))>=50:
        continue
    x,y=p.ToMM(a.GetPosition())
    x-=100
    y-=70
    order=sorted(targets,key=lambda q:hypot(q[0]-x,q[1]-y))
    path=R.search('GND',.17,[index(x,y,1)],[index(tx,ty,l) for tx,ty in order for l in [1,0]])
    if path:
        R.save('GND',.17,path)
        print('GND return',r,xyz(path[0]),xyz(path[-1]))
    else:
        print('Could not escape',r)
def pt(x,y):
    return p.VECTOR2I(p.FromMM(100+x),p.FromMM(70+y))
for n,x,y in R.vias[nv:]:
    via=p.PCB_VIA(b)
    via.SetPosition(pt(x,y))
    via.SetWidth(p.FromMM(.6))
    via.SetDrill(p.FromMM(.3))
    via.SetNet(b.FindNet(n))
    b.Add(via)
    model['vias'].append(dict(x=x,y=y,d=.6,net=n))
for n,z,w,points in R.tracks[nt:]:
    for (x,y),(u,v) in zip(points,points[1:]):
        tr=p.PCB_TRACK(b)
        tr.SetStart(pt(x,y));tr.SetEnd(pt(u,v))
        tr.SetLayer([p.F_Cu,p.B_Cu][z])
        tr.SetWidth(p.FromMM(w));tr.SetNet(b.FindNet(n))
        b.Add(tr)
        model['tracks'].append(dict(x1=x,y1=y,x2=u,y2=v,width=w,net=n,side='FB'[z]))
if nt<len(R.tracks):
    b.BuildConnectivity()
    filler=p.ZONE_FILLER(b)
    assert filler.Fill(b.Zones())
    js.write_text('window.BOARD='+json.dumps(model,separators=(',',':'))+';\n',encoding='utf8')
    inspect()
assert p.SaveBoard(str(out),b,True)

