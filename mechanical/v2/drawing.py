"""Orthographic assembly sheet from the planar CAD faces and Rev B board manifest."""
from solid import Solid,OUT,bore,normal,rounded,np
from model import model
import json
from math import radians,sin,cos
from xml.etree import ElementTree

svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="1320" viewBox="0 0 1280 1320">',
     '<rect width="1280" height="1320" fill="#10171c"/>',
     '<rect x="752" y="102" width="489" height="1092" rx="20" fill="#182229"/>']

def label(x,y,title,size=15,color='#b3c1ca',weight=400):
    svg.append(f'<text x="{x}" y="{y}" font-size="{size}" font-family="Segoe UI,sans-serif" font-weight="{weight}" fill="{color}">{title}</text>')

def line(x,y,u,v,style=''):
    svg.append(f'<path d="M{x} {y} L{u} {v}" fill="none" stroke="#5d7478" stroke-width="1" {style}/>')

az,el=map(radians,[32,24])
front=np.array([sin(az)*cos(el),-cos(az)*cos(el),sin(el)])
across=np.array([cos(az),sin(az),0.])
down=np.cross(across,front)
sun=np.array([-.2,-.7,.68])

def render(solid,origin,scale,offset,color):
    rgb=np.array([int(color[i:i+2],16) for i in [0,2,4]])
    def project(r):
        pos=np.array(r)+offset
        return np.column_stack((pos@across,pos@down))*scale+origin
    def path(r):
        return 'M'+' '.join(f'{x:.1f},{y:.1f}' for x,y in project(r))+'Z'
    def key(face):
        # Larger front-facing caps cover inner surfaces in this illustration.
        return (np.array(face[0])@front).mean()
    for face in sorted(solid.faces,key=key):
        n=normal(face[0])
        if n@front<.001:
            continue
        light=.46+.4*max(0,n@sun)+.17*max(0,n@front)
        fill='#%02x%02x%02x'%tuple(np.minimum(rgb*light,255).astype(int))
        d=''.join(path(r) for r in face)
        svg.append(f'<path d="{d}" fill="{fill}" fill-rule="evenodd" stroke="{fill}" stroke-width=".5"/>')

solids={s.name:s for s in model()}
board=json.loads((OUT.parents[1]/'hardware/v2/board.js').read_text(encoding='utf-8-sig').split('=',1)[1].rstrip(';\n '))
solids['pcb']=Solid('pcb').slab(11,12.6,rounded(0,17,60,60,4),[bore(x,y,2.2) for x in [-26,26] for y in [-9,43]])
solids['gauge']=Solid('gauge').slab(-10,-2,rounded(0,0,40,32,3))
solids['oled']=Solid('oled').slab(0,1,rounded(0,0,28,28,2)).place((0,-43,86),(1,3,-2))
solids['servo']=Solid('servo').slab(4,29,rounded(5.5,-22,23,12.2,1))
for ref in board['parts']:
    if ref['side']=='F' and ref['ref'][0] not in 'HE':
        w,h=ref['w'],ref['h']
        part=rounded(30-ref['x'],ref['y']-13,w,h,.1)
        solids[ref['ref']]=Solid(ref['ref']).slab(12.6,16 if ref['ref'][0]=='J' or ref['ref']=='U1' else 14,part)
for side in [-1,1]:
    solids['eye'+str(side)]=Solid('eye').slab(0,.1,rounded(5*side,0,4.5,8,2)).place((0,-46,86),(1,3,-2))
    solids['cheek'+str(side)]=Solid('blush').slab(0,.1,rounded(25*side,-9,9,4,2)).place((0,-46,86),(1,3,-2))
solids['lens']=Solid('lens').slab(0,.1,bore(0,22,5)).place((0,-46,86),(1,3,-2))
green='#bdff78'
label(42,55,'N O V A   /   A W A K E N I N G',20,green,700)
label(42,83,'MECHANICAL   •   EXPLODED STACK    /    mm',14)
label(965,60,'REV B     /     20 DEC 2026',16,'#d3e3e4',600)
line(346,178,346,1178,'stroke-dasharray="4 6"')

def assembly(explode):
    e=1 if explode else 0
    def show(name,z=0,color='e6ecec',x=0,y=0):
        render(solids[name],(346,960) if e else (999,510),3.03 if e else 3.02,(x*e,y*e,z*e),color)
    if e:
        show('cell_plinth',-52,'6e838f')
        show('gauge',-49,'f0b269')
    show('base')
    if e:
        show('pcb',56,'168377')
        for ref in reversed(board['parts']):
            key=ref['ref']
            if key in solids:
                show(key,56,'eac77c' if key[0]=='J' else 'a8c0c9' if key=='U1' else '475964')
        show('servo',61,'3985da')
        show('pan_saddle',66,'b9cdd5')
    show('deck',84,'cedce0')
    show('left',74,x=-22)
    show('idler',74,'768c9d',x=-34)
    show('beam',110,'8498ab')
    show('head',162,x=15,y=25)
    show('upper',162,'a7b3bc',y=-2)
    show('lower',162,'a7b3bc',y=-2)
    show('camera',162,'a7b3bc',y=-2)
    show('oled',162,'233341',y=-23)
    for side in ['-1','1']:
        show('eye'+side,162,'beffff',y=-23)
        show('cheek'+side,162,'ff977d',y=-72,x=9)
    show('mask',162,'46535f',y=-72,x=9)
    show('lens',162,'85b9dc',y=-72,x=9)
    show('right',110,x=18)
assembly(1)
assembly(0)
for i,(x,y,title,detail) in enumerate([
    (495,210,'Head shell','86 × 64 × 50   R13'),
    (500,484,'Tilt fork','Ø22   /   5 mm arms'),
    (447,639,'Pan deck','±40° cable sweep'),
    (445,753,'Rev B carrier','60 × 60   /   4 × M2'),
    (497,908,'Desktop base','90 × 34 × 100   R15'),
    (491,1138,'Optional plinth','14 mm   /   dummy only')]):
    line(x,y,548,y)
    label(560,y-3,f'0{i+1}   {title}',16,green,600)
    label(560,y+21,detail,14)
label(782,145,'NEUTRAL POSITION',14,green,600)
label(783,611,'100 × 118 × 100 mm',29,'#f8fafb',600)
label(783,639,'Chassis width × height × depth, without plinth')
for i,(name,description) in enumerate([
    ('Front carrier','25 × 14 aperture    /    Ø9 lens port'),
    ('Joint centres','Tilt Z86    /    pan 22 forward of centre'),
    ('Pitch sweep','±20°    /    3.38 mm minimum beam gap'),
    ('PCB supports','52 × 52 pattern    /    Z11 seat'),
    ('Service entry','Rear 18 × 10 opening    /    centre Z14.5'),
    ('Unpowered gauge','40 × 8 × 32    /    3.6 total height margin')]):
    y=700+i*81
    line(783,y,1209,y)
    label(783,y+29,name,17,'#edf5f8',600)
    label(783,y+56,description)
line(42,1232,1238,1232)
label(42,1265,'PROTOTYPE   /   ILLUSTRATION',14,green,600)
label(311,1265,'Sensor, servo and PCB bodies simplified. Fasteners, wiring, bush retainers and external trim omitted.')
label(311,1290,'Use the CAD source for dimensions. Verify hardware, joint travel, optical stack and cable clearance before assembly.',14)
out=''.join(svg)+'</svg>'
ElementTree.fromstring(out)
(OUT/'exploded.svg').write_text(out,encoding='utf8')
