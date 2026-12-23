"""NOVA / Awakening. Edit primary measurements here, then run build.py."""
from itertools import product
from math import sin,cos,radians
from solid import Solid, rounded, bore, point, np

# Global coordinates from desk centre. +X right, +Y rear, +Z up.
W,D,H,R = 90,100,34,15
HW,HH,HD,HR = 86,64,50,13
wall = 2.4
pivot = 86
pan = -22
yaw_limit,tilt_limit = 40,20
board_y = 17
pcb_mounts=list(product([-26,26],[board_y-26,board_y+26]))
lid_mounts=list(product([-37,37],[-36,36]))
servo_mounts=list(product([-12.5,23.5],[pan-5,pan+5]))
tray_mounts=list(product([-34,34],[-28,28]))
head_mounts=list(product([-33,33],[-22,22]))
beam_bottom,beam_top=H+5,H+10
gap,arm=2,5
half=HW/2+gap
hinge=11
pilot,clearance=1.65,2.4
offset=5.5   # SG90 body centre from gear axis. Check on the selected sample.
pitch=27     # Ear spacing, also a fit hypothesis.
def holes(coords,d=clearance):
    return [bore(x,y,d) for x,y in coords]
def posts(coords,end,d=5.4):
    return [(bore(x,y,d),bore(x,y,pilot),end) for x,y in coords]

def arc_stop(x,y,r,width,half_angle):
    a=np.linspace(radians(-half_angle),radians(half_angle),25)
    return [point((x+v*cos(t),y+v*sin(t))) for v,ts in
            [(r+width/2,a),(r-width/2,a[::-1])] for t in ts]

def base():
    # Board faces up with J1 to rear. Keep rear cable throat above the floor.
    outer=rounded(0,0,W,D,R)
    inner=rounded(0,0,W-2*wall,D-2*wall,R-wall)
    mounts=posts(pcb_mounts,11,4.7)+posts(lid_mounts,H-wall)+posts(servo_mounts,22)
    tray=Solid('base').shell(0,wall,H-wall,outer,inner,holes(tray_mounts),mounts)
    tray.pierce(1,D/2-wall,D/2,rounded(14.5,0,10,18,2))
    for y in [2,6,10,14,18]:
        tray.pierce(0,W/2-wall,W/2,rounded(y,13,2,14,1))
    yield tray

    # Swept path of the wire feed as pan rotates either way.
    arc=np.linspace(radians(180-yaw_limit-10),radians(180+yaw_limit+10),41)
    sweep=[point((r*cos(t),pan+r*sin(t))) for r,ts in [(31,arc),(21,arc[::-1])] for t in ts]
    slot=rounded(offset,pan,24,13.4,1)
    yield Solid('deck').slab(H-wall,H,outer,holes(lid_mounts)+[sweep,slot,arc_stop(0,pan,31,4,48)])
    plate=rounded(offset,pan,42,16,2)
    ears=[(offset+i*pitch/2,pan) for i in [-1,1]]
    yield Solid('pan_saddle').slab(22,24.4,plate,[slot]+holes(servo_mounts)+holes(ears,2.1))
    # Optional unpowered gauge plinth. Four nonconductive screws from above.
    straps=[rounded(x,y,4.2,1.8,.9) for x,y in product([-12,12],[-19,19])]
    yield Solid('cell_plinth').shell(-14,-14+wall,0,outer,inner,straps,posts(tray_mounts,0,6))

def blind(part,side,cut,length):
    """Blind bores in the two ends of the yoke cross member."""
    a=side*half
    b=a-length*side
    target,=[f for f in part.faces if all(p[0]==a for p in f[0])]
    rim=[(a,y,z) for y,z in cut[::side]]
    foot=[(b,y,z) for _,y,z in rim]
    target.append(rim[::-1])
    part.faces.append([foot])
    for i in range(len(rim)):
        part.faces.append([[rim[i-1],rim[i],foot[i],foot[i-1]]])

def fork():
    # All parts rotate about (0,pan) on the horizontal plane.
    horn=holes([(-8,pan),(8,pan)])+[bore(0,pan,8)]
    beam=Solid('beam').slab(beam_bottom,beam_top,rounded(0,pan,half*2,20,0),
                            horn+[bore(-26,pan,7),bore(31,pan,2.1)])
    for sign in [-1,1]:
        for y in [pan-5.5,pan+5.5]:
            blind(beam,sign,bore(y,beam_bottom+2.5,pilot),10)
    yield beam
    for sign in [-1,1]:
        # Local XY = global YZ. Ends held by radial screws into pilot bores.
        profile=[(pan-hinge,beam_bottom),(pan+hinge,beam_bottom)]
        profile += [point((pan+hinge*cos(t),pivot+hinge*sin(t))) for t in np.linspace(0,np.pi,25)]
        feet=holes([(y,beam_bottom+2.5) for y in [pan-5.5,pan+5.5]])
        if sign<0:
            name,apertures='left',[bore(pan,pivot,10.6),arc_stop(pan,pivot,8.4,3.2,32)]
        else:
            name,apertures='right',[bore(pan,pivot,7)]+holes([(pan,pivot+i) for i in [-7,7]])
        start=half if sign>0 else -half-arm
        yield Solid(name).slab(start,start+arm,profile,feet+apertures).place((0,0,0),(2,3,1))
    # Hollow left idler, flanges and retainers separate.
    yield Solid('idler').slab(-half-arm,-HW/2+wall+1,bore(pan,pivot,10),[bore(pan,pivot,7)]).place((0,0,0),(2,3,1))

def head():
    # Local XY = global XZ. Positive local Z faces the observer.
    pos=(0,pan,pivot)
    orient=(1,3,-2)
    outer=rounded(0,0,HW,HH,HR)
    inner=rounded(0,0,HW-2*wall,HH-2*wall,HR-wall)
    seat=HD/2-wall
    acoustic=[rounded(x,0,2,12-abs(x)/2,1) for x in range(-8,9,4)]
    cup=Solid('head').shell(-HD/2,-seat,seat,outer,inner,acoustic,posts(head_mounts,seat,6))
    cup.pierce(0,-HW/2,-HW/2+wall,bore(0,0,10.6))
    cup.pierce(0,-HW/2,-HW/2+wall,bore(0,-8.4,2.1))
    for opening in [rounded(0,-offset,13.4,24,1)]+holes([(0,-offset+i*pitch/2) for i in [-1,1]],2.1):
        cup.pierce(0,HW/2-wall,HW/2,opening)
    yield cup.place(pos,orient)
    windows=[rounded(0,0,25,14,1),bore(0,22,9)]
    windows += [rounded(x,-9,9,4,2) for x in [-25,25]]
    # Insulating bridge straps across OLED edges, plus camera clamp.
    ties=holes(list(product([-17,17],[-11,11]))+[(-9,22),(9,22)],2.2)
    yield Solid('mask').slab(seat,HD/2,outer,windows+holes(head_mounts)+ties).place(pos,orient)
    for name,y in [('upper',11),('lower',-11),('camera',22)]:
        w=18 if name=='camera' else 34
        a=seat-(10 if name=='camera' else 6)
        yield Solid(name).slab(a-2,a,rounded(0,y,w+6,5,2),holes([(-w/2,y),(w/2,y)],2.2)).place(pos,orient)

def model():
    return [*base(),*fork(),*head()]
