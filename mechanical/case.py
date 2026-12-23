"""NOVA A. Parametric, closed surface meshes in mm. Run with Python, numpy, scipy.
Coordinates in plan match KiCad, y increases down. Mirror y for front-facing STL.
Generates matching OpenSCAD extrusions from the same sectional polygons.
"""
from math import sin,cos,pi,hypot,ceil
from pathlib import Path
from collections import Counter
from itertools import pairwise
from scipy.spatial import Delaunay
import numpy as np
import json,struct
folder=Path(__file__).resolve().parent
floor=2.4
seat=10
board_top=seat+1.6
lid=22
height=24
mounts=[(4,4),(56,4),(56,56),(4,56)]
def rounded(x,y,w,h,r):
    out=[]
    for a,dx,dy in [(0,1,1),(90,-1,1),(180,-1,-1),(270,1,-1)]:
        for i in range(13):
            t=(a+90*i/12)*pi/180
            pt=(round(x+dx*(w/2-r)+r*cos(t),5),round(y+dy*(h/2-r)+r*sin(t),5))
            if not out or pt!=out[-1]:out.append(pt)
    return out[:-1] if out[0]==out[-1] else out
def circle(x,y,r):return rounded(x,y,2*r,2*r,r)
def edges(p):return pairwise(p+[p[0]])
def fine(p):
    points=[]
    for (x,y),(u,v) in edges(p):
        n=1 if x!=u and y!=v else ceil(hypot(u-x,v-y)/.75)
        assert n
        points.extend([(round(x+(u-x)*i/n,5),round(y+(v-y)*i/n,5)) for i in range(n)])
    return points
def contains(x,y,p):
    yes=False
    for (u,v),(a,b) in edges(p):
        if (y>v)!=(y>b) and x<(a-u)*(y-v)/(b-v)+u:yes=not yes
    return yes
def surface(z,perimeter,holes,up):
    vertices=sum([fine(p) for p in [perimeter]+holes],[])
    for f in Delaunay(vertices).simplices:
        pts=[vertices[i] for i in f]
        x,y=[sum(v)/3 for v in zip(*pts)]
        if contains(x,y,perimeter) and not any(contains(x,y,p) for p in holes):
            if not up:pts.reverse()
            faces.append([(a,b,z) for a,b in pts])
def walls(p,z0,z1,inside=False):
    if inside:z0,z1=z1,z0
    for (x,y),(a,b) in edges(fine(p)):
        q,r,s,t=(x,y,z0),(a,b,z0),(a,b,z1),(x,y,z1)
        faces.extend([[q,r,s],[q,s,t]])
def scad(z0,z1,border,holes=()):
    def poly(p):return 'polygon('+json.dumps(p)+');'
    statements.append(f'translate([0,0,{z0}])linear_extrude({z1-z0})difference(){{'+poly(border)+''.join(map(poly,holes))+'}')
def save(name):
    # STL coordinates use right-handed X right, Y up, Z toward viewer.
    mesh=np.array(faces)[:,::-1,:]
    mesh[:,:,1]=60-mesh[:,:,1]
    triangles=mesh.tolist()
    count=Counter((tuple(a),tuple(b)) for tri in triangles for a,b in edges(tri))
    bad=[k for k,v in count.items() if v!=1 or count[k[::-1]]!=1]
    assert not bad,(len(bad),bad[:4])
    cross=np.cross(mesh[:,1]-mesh[:,0],mesh[:,2]-mesh[:,0])
    volume=(cross*mesh[:,0]).sum()/6
    lengths=np.linalg.norm(cross,axis=1)
    assert volume>0 and np.min(lengths)>1e-9
    print(name,len(mesh),'triangles, closed oriented edges, volume',round(volume,1),'mm3')
    with (folder/(name+'.stl')).open('wb') as f:
        f.write(struct.pack('<80sI',b'NOVA A - fit study, mm',len(mesh)))
        for n,t in zip(cross/lengths[:,None],mesh):
            f.write(struct.pack('<12fH',*n,*t.flat,0))
    modules.append('module '+name+'(){translate([0,60,0])mirror([0,1,0])union(){\n'+'\n'.join(statements)+'\n}}')
    statements.clear()
    faces.clear()

faces,modules,statements=[],[],[]
outer=rounded(30,30,80,68,10)
inner=rounded(30,30,75.2,63.2,7.6)
bosses=[circle(x,y,2.35) for x,y in mounts]
pilots=[circle(x,y,.82) for x,y in mounts]
vents=[rounded(54,y,9,1.4,.7) for y in (9,12,15)]+[circle(45+dx,29+dy,.8) for dx,dy in [(0,0),(0,3),(0,-3),(3,0),(-3,0)]]
surface(0,outer,vents,False)
surface(floor,inner,vents+bosses,True)
surface(seat,outer,[inner],True)
walls(outer,0,seat)
walls(inner,floor,seat,True)
for v in vents:walls(v,0,floor,True)
scad(0,floor,outer,vents)
scad(floor,seat,outer,[inner])
for b,p in zip(bosses,pilots):
    walls(b,floor,seat)
    walls(p,floor,seat,True)
    surface(seat,b,[p],True)
    surface(floor,p,[],True)
    scad(floor,seat,b,[p])
save('tray')
# Recess the rear of the touch electrode opening with a separate insulating cap.
cut=[circle(x,y,1.2) for x,y in mounts]
windows=[rounded(30,30,25,14,1),circle(30,7,5.25),
         rounded(11,40,8,3.6,1.8),rounded(49,40,8,3.6,1.8),
         circle(13,51,1.6),circle(47,51,1.6),circle(47,56,1)]
# Split the rim across the USB cable throat.
def split(p):
    i=next(i for i,(a,b) in enumerate(edges(p)) if a[0]>38 and b[0]<22)
    y=p[i][1]
    return [(22,y)]+p[i+1:]+p[:i+1]+[(38,y)]
out=split(outer)
inn=split(inner)
wall=out+inn[::-1]
opening=inn+[(38,64),(22,64)]
surface(height,out,windows+cut,True)
surface(lid,opening,windows+bosses,False)
surface(seat,wall,[],False)
walls(out,lid,height)
walls(wall,seat,lid)
for w in windows:walls(w,lid,height,True)
scad(lid,height,out,windows+cut)
scad(seat,lid,wall)
for b,p in zip(bosses,cut):
    walls(b,board_top,lid)
    walls(p,board_top,height,True)
    surface(board_top,b,[p],False)
    scad(board_top,lid,b,[p])
save('bezel')
# Print twice on the flat end, install under the sides, leaving center cable exit clear.
slot=height+.8
foot=[(-25,0),(25,0),(25,5),(slot/2+4,33),(slot/2,33),(slot/2,23),
      (-slot/2,23),(-slot/2,33),(-slot/2-4,33),(-25,5)]
foot=[(x+30,y+15) for x,y in foot]
surface(0,foot,[],False)
surface(12,foot,[],True)
walls(foot,0,12)
scad(0,12,foot)
save('cradle')
(folder/'NOVA.scad').write_text('// Generated from case.py, mm. Edit separation for exploded view.\nseparation=12;\n'+'\n'.join(modules)+
 '\ncolor("gainsboro") tray();\ncolor("dimgray") translate([0,0,10+separation])cube([60,60,1.6]);\ncolor("ivory")translate([0,0,2*separation])bezel();\n// Render cradle() alone for one support.\n',encoding='utf8')
