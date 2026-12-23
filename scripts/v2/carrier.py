"""Extend Rev A in memory. Preserve USB, bypass, IMU escape and supply layout."""
from pathlib import Path
import os, sys, json, uuid, math
import pcbnew as p
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'scripts'))
from routing import Router,index,xyz
lib=Path(os.environ.get('KICAD10_FOOTPRINT_DIR','D:/KiCad/share/kicad/footprints'))
out=root/'hardware/v2'
board=p.LoadBoard(str(root/'hardware/kicad/NOVA.kicad_pcb'))
P={d['ref']:d for d in json.loads((out/'parts.json').read_text())}
loc={'J3':(8.0,7.5,90),'J4':(22.5,16.25,0),'J5':(11.0,57,90),
     'J6':(2.5,51.25,90),'J7':(43,15,90),'J8':(54.5,24,0),
     'R15':(5.0,45.5,90),'R16':(7.5,45.5,90)}
M=p.FromMM
def at(x,y): return p.VECTOR2I(M(100+x),M(70+y))
def locmm(a): return round(p.ToMM(a.x)-100,5),round(p.ToMM(a.y)-70,5)
def net(n):
    obj=board.FindNet(n)
    if obj is None:
        obj=p.NETINFO_ITEM(board,n)
        board.Add(obj)
    return obj
def fields(f,d):
    for key,val in [('MPN',d['mpn']),('Description',d['description']),('Datasheet',d['url'])]:
        f.SetField(key,val or '-')
        a=f.GetField(key)
        a.SetText(val)
        a.SetVisible(False)
        a.SetPosition(f.GetPosition())

for ref,(x,y,a) in loc.items():
    d=P[ref]
    library,name=d['footprint'].split(':')
    f=p.FootprintLoad(str(lib/(library+'.pretty')),name)
    f.ResetUuid()
    for item in list(f.Pads())+list(f.GraphicalItems()): item.ResetUuid()
    f.SetFPID(p.LIB_ID(library,name))
    f.SetReference(ref)
    f.SetValue(d['value'])
    path=p.KIID_PATH()
    path.append(p.KIID(str(uuid.uuid5(uuid.NAMESPACE_URL,'nova/'+ref))))
    f.SetPath(path)
    f.Reference().SetVisible(False)
    f.Value().SetVisible(False)
    f.SetPosition(at(x,y))
    board.Add(f)
    if a: f.Rotate(at(x,y),p.EDA_ANGLE(a,p.DEGREES_T))
    fields(f,d)
    for pad in f.Pads(): pad.SetNet(net(d['pins'][pad.GetNumber()]))
u=board.FindFootprintByReference('U1')
fields(u,P['U1'])
changed=set()
for pad in u.Pads():
    if not pad.GetNumber(): continue
    n=P['U1']['pins'][pad.GetNumber()]
    if n and n!=pad.GetNetname():
        assert pad.GetNetname().startswith('unconnected-')
        pad.SetNet(net(n))
        changed.add(n)
assert len(changed)==20
for t in board.GetDrawings():
    if isinstance(t,p.PCB_TEXT):
        if t.GetText()=='REV A   /   2026': t.SetText('REV B   /   HOLD')
        if t.GetText()=='NOVA': t.SetTextSize(p.VECTOR2I(M(3),M(3)))
        if t.GetText()=='01  /  S3': t.SetText('02  /  S3')
def label(s,x,y):
    t=p.PCB_TEXT(board)
    t.SetText(s)
    t.SetPosition(at(x,y))
    t.SetTextSize(p.VECTOR2I(M(.85),M(.85)))
    t.SetTextThickness(M(.14))
    t.SetLayer(p.F_SilkS)
    board.Add(t)
for s,x,y in [('J3 CAM',13.5,5),('J4',22.5,14),('J5 I2S',20.5,57),('J6 CTRL',5.5,48.75),('J7 I2C',46,12),('J8 RGB',54,21.25)]: label(s,x,y)
layers=[p.F_Cu,p.B_Cu]
R=Router()
R.novias=[(37,25,4.5,4.5),(54,12,2.5,2.5)]
for i in range(10): R.obstacles.append(('#plane',1,21+i,38+i,2,2))
R.obstacles += [('#plane',1,18.5,37,4,2),('#plane',1,30,51.5,2,3.5)]
for l in (0,1):
    R.obstacles.append(('PAD' if l==0 else '#touch',l,30,7,12,12))
    for x,y in [(4,4),(4,56),(56,4),(56,56)]: R.obstacles.append(('#mount',l,x,y,5,5))
items=[]
extra=[]
targets={}
reroute={'BOOT','PAD','SDA','SCL','EN'}
for ref,d in P.items():
    f=board.FindFootprintByReference(ref)
    pads=[]
    for pad in f.Pads():
        faces=tuple(i for i,l in enumerate(layers) if pad.IsOnLayer(l))
        if not faces: continue
        n=pad.GetNetname()
        num=pad.GetNumber()
        px,py=locmm(pad.GetPosition())
        w,h=p.ToMM(pad.GetBoundingBox().GetSize())
        for l in faces: R.obstacles.append((n,l,px,py,w,h))
        pads.append(dict(number=num,x=px,y=py,w=w,h=h,net=n,both=len(faces)>1,drill=p.ToMM(pad.GetDrillSize().x)))
        sites=tuple(index(px,py,l) for l in faces)
        if ref in loc: extra.append((ref,n,px,py,faces,w/2,h/2))
        if n in changed|reroute: R.pads.setdefault(n,[]).append(sites)
        elif n in ('SCL','SDA','+3V3','+5V','RGB_IN'):
            targets.setdefault(n,[]).append((ref,sites))
    box=f.GetBoundingBox(False,False)
    cx,cy=locmm(box.GetCenter())
    w,h=p.ToMM(box.GetSize())
    if ref=='U1':cx,cy,w,h=6.68,25,25.5,18
    items.append(dict(**d,x=cx,y=cy,w=w,h=h,side='F' if f.GetLayer()==p.F_Cu else 'B',pads=pads))

removed=[]
for t in list(board.GetTracks()):
    n=t.GetNetname()
    if n in reroute or (isinstance(t,p.PCB_VIA) and locmm(t.GetPosition())==(15.125,35)):
        board.Remove(t)
        removed.append(t)
        continue
    if isinstance(t,p.PCB_VIA):
        x,y=locmm(t.GetPosition())
        if any(abs(x-px)<w+.54 and abs(y-py)<h+.54 for ref,_,px,py,faces,w,h in extra):
            if n=='GND':
                board.Remove(t)
                removed.append(t)
                continue
            print('Check via',x,y,n)
        R.vias.append((n,x,y))
    else:
        side=layers.index(t.GetLayer())
        a,b=locmm(t.GetStart()),locmm(t.GetEnd())
        R.tracks.append((n,side,p.ToMM(t.GetWidth()),[a,b]))
nv,nt=len(R.vias),len(R.tracks)
# Give the constrained BME escape and touch lead priority before general routing.
R.tracks.append(('SCL',1,.20,[(53,11),(53,10.75),(54,9.75),(54,8.375),(53.875,8.25),(52.625,8.25),(49.875,11),(44,11)]))
R.pads['SCL'].remove((index(53,11,1),))
R.route(set(R.pads)-{'PAD'})
R.route({'PAD'})
for n,pairs in targets.items():
    ends=[i for ref,sites in pairs if ref not in loc for i in sites]
    for ref,sites in pairs:
        if ref not in loc: continue
        x,y,_=xyz(sites[0])
        ends.sort(key=lambda i:math.dist((x,y),xyz(i)[:2]))
        for w in ([.4,.25,.2] if n.startswith('+') else [.2,.16]):
            path=R.search(n,w,sites,ends)
            if path:
                R.save(n,w,path)
                ends.extend(path)
                break
        else: print('FAILED',ref,n,xyz(sites[0]))
# Two top-side returns isolated by the audio fanout in the initial fill.
# Escape through a free via site if needed, joining existing stitches.
for ref,pin in [('D1','3'),('R15','2')]:
    a=board.FindFootprintByReference(ref).FindPadByNumber(pin)
    x,y=locmm(a.GetPosition())
    targets=[(tx,ty) for n,tx,ty in R.vias[:nv] if n=='GND']
    if ref=='D1': targets=[(2.5,51.25),(11,57),(5,44.675)]
    targets.sort(key=lambda q:math.dist(q,(x,y)))
    path=R.search('GND',.17,[index(x,y,0)],[index(tx,ty,l) for tx,ty in targets for l in ((0,) if (tx,ty)==(5,44.675) else (0,1))])
    assert path,ref
    R.save('GND',.17,path)
for n,x,y in R.vias[nv:]:
    t=p.PCB_VIA(board)
    t.SetPosition(at(x,y))
    t.SetWidth(M(.6))
    t.SetDrill(M(.3))
    t.SetNet(net(n))
    board.Add(t)
for n,z,w,pts in R.tracks[nt:]:
    for a,b in zip(pts,pts[1:]):
        t=p.PCB_TRACK(board)
        t.SetStart(at(*a))
        t.SetEnd(at(*b))
        t.SetLayer(layers[z])
        t.SetWidth(M(w))
        t.SetNet(net(n))
        board.Add(t)
board.BuildConnectivity()
assert p.ZONE_FILLER(board).Fill(board.Zones())
board.BuildConnectivity()
for a in (pad for ref in P for pad in board.FindFootprintByReference(ref).Pads()):
    if a.GetNetname()=='GND' and len(board.GetConnectivity().GetConnectedItems(a))<50:
        print('island',a.GetParentFootprint().GetReference(),a.GetNumber(),locmm(a.GetPosition()))
assert p.SaveBoard(str(out/'NOVA.kicad_pcb'),board,True)
tracks=[dict(x1=x,y1=y,x2=a,y2=b,width=w,net=n,side='FB'[z]) for n,z,w,pts in R.tracks for (x,y),(a,b) in zip(pts,pts[1:])]
vias=[dict(x=x,y=y,d=.6,net=n) for n,x,y in R.vias]
(out/'board.js').write_text('window.BOARD='+json.dumps(dict(width=60,height=60,parts=items,tracks=tracks,vias=vias),separators=(',',':'))+';\n',encoding='utf8')
print(len(items),'parts',len(tracks),'tracks',len(vias),'vias')
