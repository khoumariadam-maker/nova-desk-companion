"""Projected case.py profiles and KiCad board data. Part bodies are illustrative."""
from case import *
source=(folder.parent/'simulator/board.js').read_text(encoding='utf8')
pcb=json.loads(source.split('=',1)[1].strip().rstrip(';'))
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1150" height="1200" viewBox="0 0 1150 1200"><rect width="100%" height="100%" fill="#12161b"/>']
def path(p):
    return 'M'+' '.join(f'{x},{y}' for x,y in p)+'Z'
def shape(points,holes=(),color='#e2e6ec',stroke='#626c74'):
    d=path(points)+''.join(path(h) for h in holes)
    svg.append(f'<path d="{d}" fill="{color}" fill-rule="evenodd" stroke="{stroke}" stroke-width=".12"/>')
def label(x,y,value,size=17,col='#b6c3cf'):
    svg.append(f'<text x="{x}" y="{y}" fill="{col}" font-size="{size}" font-family="Segoe UI,sans-serif">{value}</text>')
def begin(z):svg.append(f'<g transform="matrix(6.6 1.55 -3.15 2.65 310 {510-8*z})">')
def end():svg.append('</g>')
def layer(z,depth,border,holes,top,side):
    for i in range(int(depth*4)):
        begin(z-depth+i/4);shape(border,holes,side,side);end()
    begin(z);shape(border,holes,top);end()
def detail(y,n,title,lines):
    label(842,y,'0'+str(n)+'   /   '+title,21,'#c1fa79')
    for i,s in enumerate(lines):label(842,y+36+i*27,s,15)
label(50,49,'N O V A   /   A',22,'#c1fa79')
label(50,77,'EXPLODED ASSEMBLY      •      mm',14)
label(842,52,'80 × 68 × 24',26,'#f5f6fa')
label(842,79,'Rev A   /   Fit study',16)
svg.append('<g transform="translate(0 74)">')
layer(-33.6,2.4,outer,vents,'#a7afb8','#747e89')
for b,p in zip(bosses,pilots):layer(-26,7.6,b,[p],'#e4ebef','#8e98a2')
layer(-26,7.6,outer,[inner],'#f8f9fa','#9ba3af')
for x,y in mounts:
    svg.append(f'<path d="M{310+x*6.6-y*3.15} {510+x*1.55+y*2.65+208}v-630" fill="none" stroke="#c0fa6a" stroke-dasharray="6 6" opacity=".6"/>')
svg.append('</g><g transform="translate(0 48)">')
layer(9,1.6,rounded(30,30,60,60,4),[circle(x,y,1.1) for x,y in mounts],'#1b252b','#606960')
begin(9)
for tr in pcb['tracks']:
    if tr['side']=='F':
        svg.append('<path d="M{x1},{y1} L{x2},{y2}" stroke="#906445" stroke-width="{width}"/>'.format(**tr))
for p in pcb['parts']:
    if p['side']!='F' or p['ref'].startswith('H'):continue
    for q in p['pads']:shape(rounded(q['x'],q['y'],q['w'],q['h'],min(.12,q['w']/4,q['h']/4)),color='#d2af6b',stroke='none')
end()
for p in pcb['parts']:
    if p['side']!='F' or p['ref'][0] in 'HE':continue
    x,y,w,h=[p[k] for k in ['x','y','w','h']]
    dz={'J1':3,'U1':3.2,'J2':6}.get(p['ref'],1.2)
    layer(9+dz,dz,rounded(x,y,w*.91,h*.91,.15),[],'#bec6ce' if dz>2 else '#38434c','#6a7078')
begin(11)
for x in (11,49):shape(circle(x,40,2),color='#ff6683')
shape(circle(30,7,5),color='#e5bc79')
end()
layer(21,2.5,rounded(30,30,28,28,1),[],'#13151b','#565b61')
begin(21)
shape(rounded(30,30,24,13,1),color='#02080b')
for x in (25,35):shape(rounded(x,30,4,7,1.5),color='#aff9ff',stroke='none')
end()
svg.append('</g>')
layer(51,12,wall,[],'#fff','#8994a2')
layer(53,2,outer,windows+cut,'#e2e6ec','#a1a9b3')
begin(53)
shape(rounded(30,31,50,31,6),windows[:1]+windows[2:4],'#151e26')
end()
detail(162,1,'FRONT',['2 mm face and vinyl mask','OLED aperture 25 × 14','Isolated touch cap at (30, 7)','Recessed access to SW1 / SW2'])
detail(486,2,'ELECTRONICS',['28 × 28 OLED envelope','6 mm minimum standoff','60 × 60 × 1.6 carrier PCB','Antenna overhang on left','USB-C exits below'])
detail(811,3,'TRAY',['Four M2 pilot bosses','7.6 mm rear component space','U5 and buzzer vents','2.4 mm rear wall'])
label(50,1170,'Illustrative projection from CAD profiles. Component heights, films and carrier fit need measurement. Screws and cradle omitted.',15)
(folder/'exploded.svg').write_text(''.join(svg)+'</svg>',encoding='utf8')
