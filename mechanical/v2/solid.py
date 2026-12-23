"""Planar B-rep in millimetres, extending V1's sectional mesh technique."""
from collections import Counter
from itertools import pairwise
from math import cos, sin, pi
from pathlib import Path
import struct
import numpy as np
from scipy.spatial import Delaunay

OUT=Path(__file__).resolve().parent

def edges(seq):
    return pairwise(seq+seq[:1])

def point(p):
    return tuple(round(float(x),5) for x in p)

def rounded(x,y,w,h,r):
    assert 0<=2*r<=min(w,h)
    result=[]
    for k,(i,j) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        for t in np.linspace(k*pi/2,(k+1)*pi/2,13 if r>6 else 8):
            p=point((x+i*(w/2-r)+r*cos(t),y+j*(h/2-r)+r*sin(t)))
            if p not in result:
                result.append(p)
    return result

def bore(x,y,d):
    return rounded(x,y,d,d,d/2)

def normal(ring):
    a=np.array(ring)
    n=np.cross(a,np.roll(a,-1,axis=0)).sum(axis=0)
    assert np.linalg.norm(n)>1e-8
    return n/np.linalg.norm(n)

def contains(q,polygon):
    x,y=q
    hit=False
    for (a,b),(c,d) in edges(polygon):
        if (b>y)!=(d>y) and x<a+(y-b)*(c-a)/(d-b):
            hit=not hit
    return hit

class Solid:
    def __init__(self,name):
        self.name,self.faces=name,[]

    def wall(self,p,a,b):
        for (x,y),(u,v) in edges(p):
            self.faces.append([[point(t) for t in [(x,y,a),(u,v,a),(u,v,b),(x,y,b)]]])

    def cap(self,z,p,holes=(),up=True):
        rings=[[point((*q,z)) for q in r] for r in [p]+[h[::-1] for h in holes]]
        self.faces.append(rings if up else [ring[::-1] for ring in rings])

    def slab(self,a,b,p,holes=()):
        self.cap(a,p,holes,False)
        self.cap(b,p,holes)
        self.wall(p,a,b)
        for h in holes:
            self.wall(h,b,a)
        return self

    def shell(self,a,b,c,outer,inner,vents,posts):
        """Cup with straight bores into posts, open end at c."""
        self.cap(a,outer,vents,False)
        self.wall(outer,a,c)
        self.cap(c,outer,[inner])
        self.wall(inner,c,b)
        self.cap(b,inner,vents+[p[0] for p in posts])
        for h in vents:
            self.wall(h,b,a)
        for p,h,end in posts:
            self.wall(p,b,end)
            self.wall(h,end,b)
            self.cap(end,p,[h])
            self.cap(b,h)
        return self

    def pierce(self,axis,start,end,cut):
        """Bore across two parallel axis-normal faces. Coordinates in cyclic order."""
        uv=[(axis+1)%3,(axis+2)%3]
        def ring(t):
            return [point(np.roll([t,*q],axis)) for q in cut]
        for z,sign in [(start,-1),(end,1)]:
            found=[]
            for face in self.faces:
                if all(abs(v[axis]-z)<1e-6 for v in face[0]):
                    border=[tuple(p[i] for i in uv) for p in face[0]]
                    if all(contains(q,border) for q in cut):
                        found.append(face)
            assert len(found)==1,(self.name,z,len(found))
            assert normal(found[0][0])[axis]*sign>.99
            found[0].append(ring(z)[::-sign])
        for (p,q),(r,s) in zip(edges(ring(end)),edges(ring(start))):
            self.faces.append([[p,q,s,r]])

    def place(self,xyz,axes=(1,2,3)):
        matrix=np.array([np.sign(k)*np.eye(3)[abs(k)-1] for k in axes])
        assert np.linalg.det(matrix)>.99
        self.faces=[[[point(np.asarray(v)@matrix+xyz) for v in r] for r in f] for f in self.faces]
        return self

    def triangulate(self):
        # Refine any missing constraint on BOTH incident faces.
        faces=self.faces
        for _ in range(12):
            triangles,split=[],{}
            for face in faces:
                n=normal(face[0])
                vertices=sum(face,[])
                assert max(abs((np.array(vertices)-vertices[0])@n))<.00001
                if len(face)==1 and len(vertices)==4:
                    triangles.extend((vertices[:3],vertices[2:]+vertices[:1]))
                    continue
                k=int(abs(n).argmax())
                uv=[(k+1)%3,(k+2)%3]
                if n[k]<0:
                    uv.reverse()
                loops=[[(p[uv[0]],p[uv[1]]) for p in ring] for ring in face]
                pts=np.array(sum(loops,[]))
                mesh=Delaunay(pts)
                lookup={v:i for i,v in enumerate(vertices)}
                assert len(lookup)==len(pts)
                seen={tuple(e) for tri in mesh.simplices.tolist() for e in edges(tri)}
                for ring in face:
                    for p,q in edges(ring):
                        u,v=lookup[p],lookup[q]
                        if (u,v) not in seen and (v,u) not in seen:
                            split[p,q]=split[q,p]=point((np.array(p)+q)/2)
                if split:
                    continue
                for tri in mesh.simplices:
                    centroid=pts[tri].mean(axis=0)
                    if contains(centroid,loops[0]) and not any(contains(centroid,h) for h in loops[1:]):
                        triangles.append([vertices[i] for i in tri])
            if not split:
                return triangles
            def refine(r):
                return [v for p,q in edges(r) for v in ([p,split[p,q]] if (p,q) in split else [p])]
            faces=[[refine(r) for r in f] for f in faces]
        raise ArithmeticError(f"Unresolved boundary in {self.name}")

    def export(self):
        mesh=np.array(self.triangulate(),dtype=np.float32)
        count=Counter(e for tri in mesh for e in edges(list(map(tuple,tri))))
        assert all(count[p,q]==count[q,p]==1 for p,q in count),self.name
        cross=np.cross(mesh[:,1]-mesh[:,0],mesh[:,2]-mesh[:,0])
        length=np.linalg.norm(cross,axis=1)
        volume=(cross*mesh[:,0]).sum(dtype=np.float64)/6
        assert min(length)>1e-8 and volume>0,self.name
        with (OUT/(self.name+'.stl')).open('wb') as f:
            f.write(struct.pack('<80sI',b'NOVA V2 / fit model in assembly coordinates / mm',len(mesh)))
            for n,t in zip(cross/length[:,None],mesh):
                f.write(struct.pack('<12fH',*n,*t.flat,0))
        return {'triangles':len(mesh),'volume_mm3':round(float(volume),2),
                'bounds_mm':np.round([mesh.min(axis=(0,1)),mesh.max(axis=(0,1))],3).tolist()}
