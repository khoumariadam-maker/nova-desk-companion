"""Small deterministic two-layer grid router for NOVA. Geometry in mm."""
from math import ceil, floor, hypot, sqrt
from heapq import heappop, heappush
from functools import lru_cache

S = 8  # grid points / mm
N = 60*S+1
NN = N*N
CLR = .17
BORDER = .55
DELTA = ((1,10),(-1,10),(N,10),(-N,10),(N+1,14),(1-N,14),(N-1,14),(-N-1,14))
def index(x,y,l):
    return round(x*S)+round(y*S)*N+l*NN
def xyz(i):
    return i%N/S, i%NN//N/S, i//NN

def stamp(b, l, x,y,w,h,r):
    # Minkowski expansion of a rectangular land by r
    left=(x-w/2)*S
    right=(x+w/2)*S
    top=(y-h/2)*S
    bottom=(y+h/2)*S
    r=r*S
    for row in range(max(0,ceil(top-r)), min(N,floor(bottom+r)+1)):
        dy=max(0,top-row,row-bottom)
        dx=sqrt(max(0,r*r-dy*dy))
        x0=max(0,ceil(left-dx))
        x1=min(N,floor(right+dx)+1)
        off=row*N+l*NN
        if x1>x0:
            b[off+x0:off+x1]=b'\x01'*(x1-x0)

def obstacle(b,layer,width,r,points):
    for a,c in zip(points,points[1:]):
        x,y=a
        dx=c[0]-x
        dy=c[1]-y
        if not dx or not dy:
            stamp(b,layer,x+dx/2,y+dy/2,abs(dx),abs(dy),r+width/2)
        else:
            n=ceil(hypot(dx,dy)*4)
            for j in range(n+1):
                stamp(b,layer,x+dx*j/n,y+dy*j/n,0,0,r+width/2+.023)

class Router:
    def __init__(self):
        self.obstacles=[]
        self.tracks=[]
        self.vias=[]
        self.pads={}
        self.novias=[]
    def mask(self,net,width):
        r=CLR+width/2
        b=bytearray(2*NN)
        v=bytearray(NN)
        for l in (0,1):
            for m in (0,60):
                stamp(b,l,m,30,0,60,BORDER+width/2)
                stamp(b,l,30,m,60,0,BORDER+width/2)
                stamp(v,0,m,30,0,60,BORDER+.3)
                stamp(v,0,30,m,60,0,BORDER+.3)
        for other,l,x,y,w,h in self.obstacles:
            if other!=net:
                stamp(b,l,x,y,w,h,r)
            stamp(v,0,x,y,w,h,CLR+.30)
        for x,y,w,h in self.novias:
            stamp(v,0,x,y,w,h,.3)
        for other,l,w,path in self.tracks:
            if net!=other:
                obstacle(b,l,w,r,path)
                obstacle(v,0,w,.3+CLR,path)
        for other,x,y in self.vias:
            if net!=other:
                for l in (0,1):
                    stamp(b,l,x,y,0,0,.30+r)
            stamp(v,0,x,y,0,0,.60+CLR)
        return b,v

    def search(self,n,w,starts,ends):
        b,v=self.mask(n,w)
        tx,ty,_=xyz(ends[0])
        tx,ty=round(tx*S),round(ty*S)
        goal=set(i for i in ends if not b[i])
        if not goal: return None
        g={}
        parent={}
        queue=[]
        for i in starts:
            if not b[i]:
                g[i]=0
                heappush(queue,(0,0,i,0))
        while queue:
            f,cost,i,d=heappop(queue)
            if cost>g[i]: continue
            if i in goal:
                path=[i]
                while path[-1] in parent:
                    path.append(parent[path[-1]])
                return path
            for step,price in DELTA:
                j=i+step
                m=cost+price+(0 if step==d or not d else 17)
                if b[j] or m>=g.get(j,10**9): continue
                g[j]=m
                parent[j]=i
                dx,dy=abs(j%N-tx),abs(j%NN//N-ty)
                heappush(queue,(m+max(dx,dy)*13+min(dx,dy)*5,m,j,step))
            if not v[i%NN]:
                j=i+NN if i<NN else i-NN
                m=cost+340
                if not b[j] and m<g.get(j,10**9):
                    g[j]=m
                    parent[j]=i
                    heappush(queue,(f+340,m,j,0))
        return None

    def save(self,n,w,path):
        turns=[path[0]]
        for a,b,c in zip(path,path[1:],path[2:]):
            if b-a!=c-b: turns.append(b)
        turns.append(path[-1])
        points=[]
        x,y,l=xyz(turns[0])
        for j in turns:
            a,b,z=xyz(j)
            if z!=l:
                self.vias.append((n,a,b))
                if len(points)>1: self.tracks.append((n,l,w,points))
                points=[]
                l=z
            points.append((a,b))
        if len(points)>1: self.tracks.append((n,l,w,points))

    def route(self,skip):
        # Kruskal tree on pad centers, then A* attaches each branch to existing copper
        edges=[]
        trees={}
        def dist(a,b):
            return hypot(b%N-a%N,b%NN//N-a%NN//N)/S
        for n,pads in self.pads.items():
            if n in skip or not n: continue
            for i,a in enumerate(pads):
                trees[n,a]={a}
                for b in pads[:i]:
                    if a==b: continue
                    length=dist(a[0],b[0])
                    edges.append((length+(0 if set(a[i]//NN for i in range(len(a))) & set(x//NN for x in b) else 2),n,a,b))
        for length,n,a,b in sorted(edges):
            A=trees[n,a]
            B=trees[n,b]
            if A is B: continue
            widths=[.2,.16]
            if n in ('+3V3','+5V','VBUS','USB_5V','VBUS_RAW'):
                widths=[.55,.38,.25,.18]
            starts=[i for pad in A for i in pad]
            ends=[i for pad in B for i in pad]
            if len(starts)>len(ends):
                starts,ends=ends,starts
            ends.sort(key=lambda i:min(dist(i,j) for j in starts))
            for w in widths:
                path=self.search(n,w,starts,ends)
                if path:
                    self.save(n,w,path)
                    merged=A|B|{tuple(path)}
                    for pad in merged: trees[n,pad]=merged
                    print('Joined',n,xyz(path[0]),xyz(path[-1]),w)
                    break
            else:
                print('FAILED',n,xyz(a[0]),xyz(b[0]))
                # leave other pairs available as fallback

