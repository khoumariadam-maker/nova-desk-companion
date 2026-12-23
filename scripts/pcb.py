"""Generate NOVA A with KiCad 10's bundled Python and standard footprints."""
from pathlib import Path
import os,sys,json,math,re
import pcbnew as p
from routing import Router,index,xyz

root=Path(__file__).resolve().parents[1]
pcb=root/'hardware/kicad'
lib=Path(os.environ.get('KICAD10_FOOTPRINT_DIR','D:/KiCad/share/kicad/footprints'))
B=p.BOARD()
B.SetCopperLayerCount(2)
M=p.FromMM
def xy(x,y):return p.VECTOR2I(M(100+x),M(70+y))
def coords(a):return round(p.ToMM(a.x)-100,5),round(p.ToMM(a.y)-70,5)
def stroke(a,b,layer=p.Edge_Cuts,width=.05,mid=None):
    g=p.PCB_SHAPE(B)
    if mid:
        g.SetShape(p.SHAPE_T_ARC)
        g.SetArcGeometry(xy(*a),xy(*mid),xy(*b))
    else:
        g.SetShape(p.SHAPE_T_SEGMENT)
        g.SetStart(xy(*a));g.SetEnd(xy(*b))
    g.SetWidth(M(width));g.SetLayer(layer);B.Add(g)
def silkscreen(s,x,y,size=1,back=False):
    t=p.PCB_TEXT(B)
    t.SetText(s)
    t.SetPosition(xy(x,y))
    t.SetTextSize(p.VECTOR2I(M(size),M(size)))
    t.SetTextThickness(M(max(.1,size*.16)))
    t.SetLayer(p.B_SilkS if back else p.F_SilkS)
    t.SetMirrored(back)
    B.Add(t)
for a,b in [((4,0),(56,0)),((60,4),(60,56)),((56,60),(4,60)),((0,56),(0,4))]:
    stroke(a,b)
for a,b,m in [((56,0),(60,4),(58.828427,1.171573)),((60,56),(56,60),(58.828427,58.828427)),((4,60),(0,56),(1.171573,58.828427)),((0,4),(4,0),(1.171573,1.171573))]:
    stroke(a,b,mid=m)
# Location, degrees and optional B (mirrored about Y before rotation)
positions={
'H1':(4,4),'H2':(56,4),'H3':(56,56),'H4':(4,56),
'E1':(30,7),'J1':(30,56.325),'J2':(26.19,17,90),
'U1':(6.68,25,90),'U2':(12,46,180,'B'),'U3':(30,49,90),
'U4':(37,25,0,'B'),'U5':(54,12,0,'B'),'U6':(23,30,180,'B'),
'SW1':(13,51),'SW2':(47,51),'D1':(11,40),'D2':(49,40),'D3':(47,56),
'BZ1':(45,29,0,'B'),'F1':(21,53,180),
'R1':(26.5,49.5,180),'R2':(33.5,49.5),'R3':(16.55,36.5,90),'R4':(18.15,36.5,90),
'R5':(4,36.75,90),'R6':(20,13,0),'R7':(29,20,180,'B'),'R8':(29,21.75,180,'B'),
'R9':(5.7,36.75,90),'R10':(20,31,90,'B'),'R11':(27,28.75,180,'B'),
'R12':(32,32,180,'B'),'R13':(36,32,180,'B'),'R14':(42.25,56),
'C1':(8.5,41,0,'B'),'C2':(5.4,46,0,'B'),'C3':(1.5,37,90),'C4':(3,32,90,'B'),
'C5':(4.5,32,90,'B'),'C6':(32.5,26.25,0,'B'),'C7':(38,29,180,'B'),
'C8':(34.75,29,0,'B'),'C9':(36,21,0,'B'),'C10':(54,9,180,'B'),
'C11':(55,15,0,'B'),'C12':(24,33,180,'B'),'C13':(5.75,40,270),'C14':(43.75,40,270),
'C15':(35.5,17,90,'B'),
'TP1':(44,5,0,'B'),'TP2':(40,5,0,'B'),'TP3':(19,47,0,'B'),
'TP4':(6.5,12,0,'B'),'TP5':(10.5,12,0,'B'),'TP6':(40,11,0,'B'),'TP7':(44,11,0,'B')}
manifest=json.loads((root/'hardware/bom/parts.json').read_text(encoding='utf8'))
import xml.etree.ElementTree as ET
nc={(n.find('node').get('ref'),n.find('node').get('pin')):n.get('name') for n in ET.parse(root/'hardware/previews/NOVA.xml').findall('nets/net') if n.get('name').startswith('unconnected')}
nets={}
cache={}
R=Router()
parts=[]
lands={}
layers=[p.F_Cu,p.B_Cu]
for part in manifest:
    ref=part['ref']
    libid=part['footprint']
    name,item=libid.split(':')
    if libid not in cache: cache[libid]=p.FootprintLoad(str((pcb if name=='NOVA' else lib)/(name+'.pretty')),item)
    f=p.FOOTPRINT(cache[libid])
    f.ResetUuid()
    for itemid in list(f.Pads())+list(f.GraphicalItems()):itemid.ResetUuid()
    assert f,libid
    f.SetFPID(p.LIB_ID(name,item))
    f.SetValue(part['value'])
    f.SetReference(ref)
    import uuid
    path=p.KIID_PATH()
    path.append(p.KIID(str(uuid.uuid5(uuid.NAMESPACE_URL,'nova/'+ref))))
    f.SetPath(path)
    f.Reference().SetVisible(False)
    f.Value().SetVisible(False)
    x,y,*opts=positions[ref]
    a=opts[0] if opts else 0
    z=int('B' in opts)
    f.SetPosition(xy(x,y))
    B.Add(f)
    if z: f.Flip(xy(x,y),p.FLIP_DIRECTION_LEFT_RIGHT)
    if a: f.Rotate(xy(x,y),p.EDA_ANGLE(a,p.DEGREES_T))

    pads=[]
    for pad in f.Pads():
        if not pad.IsOnLayer(p.F_Cu) and not pad.IsOnLayer(p.B_Cu):continue
        num=pad.GetNumber()
        n=(part['pins'][num] or nc[ref,num]) if num else None
        if n:
            if n not in nets:
                nets[n]=p.NETINFO_ITEM(B,n)
                B.Add(nets[n])
            pad.SetNet(nets[n])
        px,py=coords(pad.GetPosition())
        w,h=p.ToMM(pad.GetBoundingBox().GetSize())
        faces=tuple(i for i,l in enumerate(layers) if pad.IsOnLayer(l))
        for face in faces:
            R.obstacles.append((n,face,px,py,w,h))
        if n:
            R.pads.setdefault(n,[]).append(tuple(index(px,py,l) for l in faces))
        pads.append(dict(number=num,x=px,y=py,w=w,h=h,net=n or '',both=len(faces)>1,drill=p.ToMM(pad.GetDrillSize().x)))
        lands[ref,num]=(px,py)
    box=f.GetBoundingBox(False,False)
    w,h=p.ToMM(box.GetSize())
    cx,cy=coords(box.GetCenter())
    if ref=='U1':cx,cy,w,h=6.68,25,25.5,18
    print(ref,round(w,2),round(h,2),[(q['number'],q['x'],q['y']) for q in pads][:15])
    parts.append(dict(**part,x=cx,y=cy,w=w,h=h,side='FB'[z],pads=pads))
def emit():
    tracks=[]
    vias=[]
    for n,z,w,line in R.tracks:
        for (x1,y1),(x2,y2) in zip(line,line[1:]):
            tr=p.PCB_TRACK(B)
            tr.SetStart(xy(x1,y1));tr.SetEnd(xy(x2,y2))
            tr.SetLayer(layers[z]);tr.SetWidth(M(w));tr.SetNet(nets[n]);B.Add(tr)
            tracks.append(dict(x1=x1,y1=y1,x2=x2,y2=y2,width=w,net=n,side='FB'[z]))
    for n,x,y in R.vias:
        via=p.PCB_VIA(B)
        via.SetPosition(xy(x,y));via.SetWidth(M(.6));via.SetDrill(M(.3));via.SetNet(nets[n]);B.Add(via)
        vias.append(dict(x=x,y=y,d=.6,net=n))
    B.BuildConnectivity()
    filler=p.ZONE_FILLER(B)
    assert filler.Fill(B.Zones())
    out=pcb/'NOVA.kicad_pcb'
    assert p.SaveBoard(str(out),B,True)
    (root/'simulator/board.js').write_text('window.BOARD='+json.dumps(dict(width=60,height=60,parts=parts,tracks=tracks,vias=vias),separators=(',',':'))+';\n',encoding='utf8')
    print('Saved',len(parts),'parts',len(tracks),'segments',len(vias),'vias')
if __name__=='__main__' and '--place' in sys.argv:
    emit()
elif __name__=='__main__':
    from layout import route
    route(R,lands,B,nets,xy,stroke,silkscreen)
    emit()



