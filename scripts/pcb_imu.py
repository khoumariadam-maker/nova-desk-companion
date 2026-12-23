from pathlib import Path
import pcbnew as p,json
root=Path(__file__).resolve().parents[1]
out=root/'hardware/kicad/NOVA.kicad_pcb'
import re
js=root/'simulator/board.js'
m=json.loads(js.read_text(encoding='utf8').split('=',1)[1].strip().rstrip(';'))
def pt(x,y):
    return p.VECTOR2I(p.FromMM(100+x),p.FromMM(70+y))
remove_keys=set()
def remove(n,x,y):
    remove_keys.add((n,x,y))
    m['tracks']=[t for t in m['tracks'] if not (t['net']==n and t['side']=='B' and t['x1']==x and t['y1']==y)]
def prune(match):
    seg=match.group(0)
    x,y=map(float,re.search(r'\(start ([^ ]+) ([^\)]+)\)',seg).groups())
    net=re.search(r'\(net "([^"]+)"',seg).group(1)
    key=net,round(x-100,5),round(y-70,5)
    if key in remove_keys and '"B.Cu"' in seg:
        remove_keys.remove(key)
        return ''
    return seg
def route(n,width,*points):
    for (x,y),(u,v) in zip(points,points[1:]):
        tr=p.PCB_TRACK(b)
        tr.SetStart(pt(x,y));tr.SetEnd(pt(u,v))
        tr.SetLayer(p.B_Cu)
        tr.SetWidth(p.FromMM(width));tr.SetNet(b.FindNet(n))
        b.Add(tr)
        m['tracks'].append(dict(x1=x,y1=y,x2=u,y2=v,width=width,net=n,side='B'))
if any(t['x1']==37.25 and t['y1']==25 for t in m['tracks']):
    for t in list(m['tracks']):
        if t['net']=='GND' and t['x1']>36 and t['width']==.17:
            remove('GND',t['x1'],t['y1'])
    for x,y in [(37.75,27),(37.75,27.5),(37.25,28)]:remove('+3V3',x,y)
    for x,y in [(36.75,27),(36.75,27.75)]:remove('REGOUT',x,y)
elif any(t['x1']==36.75 and t['y1']==27.38 for t in m['tracks']):
    for x,y in [(36.75,27),(36.75,27.38),(35.5,28.63)]:remove('REGOUT',x,y)
original=any(k[0]=='GND' for k in remove_keys)
if remove_keys:
    tmp=root/'docs/pcb-check.kicad_pcb'
    text=re.sub(r'(?ms)^\t\(segment\s.*?^\t\)',prune,out.read_text(encoding='utf8'))
    assert not remove_keys,remove_keys
    tmp.write_text(text,encoding='utf8')
    b=p.LoadBoard(str(tmp))
    if original: route('+3V3',.25,(37.75,27),(37.75,28.5),(37.25,29))
    route('REGOUT',.2,(36.75,27),(36.75,27.50),(35.5,28.75),(35.5,29))
    if original: route('GND',.17,(37.25,27),(37.25,27.45),(37.14,27.56),(37.14,27.94))
    route('GND',.17,(36.25,27),(36.25,27.38),(35.72,27.91),(35.49,27.91))
    via=p.PCB_VIA(b)
    via.SetPosition(pt(35.49,27.91))
    via.SetWidth(p.FromMM(.6))
    via.SetDrill(p.FromMM(.3))
    via.SetNet(b.FindNet('GND'))
    b.Add(via)
    m['vias'].append(dict(x=35.49,y=27.91,d=.6,net='GND'))
    if original:
        via=p.PCB_VIA(b)
        via.SetPosition(pt(37.14,27.94))
        via.SetWidth(p.FromMM(.6))
        via.SetDrill(p.FromMM(.3))
        via.SetNet(b.FindNet('GND'))
        b.Add(via)
        m['vias'].append(dict(x=37.14,y=27.94,d=.6,net='GND'))
    b.BuildConnectivity()
    filler=p.ZONE_FILLER(b)
    assert filler.Fill(b.Zones())
    assert p.SaveBoard(str(out),b,True)
    js.write_text('window.BOARD='+json.dumps(m,separators=(',',':'))+';\n',encoding='utf8')
    print('Saved MPU return')


