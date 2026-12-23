import pcbnew as p
from math import *
from routing import index,xyz,stamp
def route(R,P,B,nets,xy,stroke,label):
    def track(n,*path,w=.20,l=0):
        R.tracks.append((n,l,w,[P[tuple(pt.split('.'))] if isinstance(pt,str) else pt for pt in path]))
    track('USB_D-','J1.A7',(30.25,51.87),(29.95,51.57),(29.55,51.57),(29.25,51.87),'J1.B7')
    track('USB_D-',(29.25,51.87),(29.05,51.67),'U3.1')
    track('USB_D+','J1.A6',(29.75,53.42),(30.05,53.72),(30.45,53.72),(30.75,53.42),'J1.B6',(30.75,51.5),(30.95,51.3),'U3.3')
    for side,s in [('-',-1),('+',1)]:
        x=30+s*.95
        track('USB_D'+side,(x,50.1375),(x,47.8625))
        track('ESP_D'+side,'R'+('3' if s==-1 else '4')+'.2','U1.'+('13' if s==-1 else '14'))
    track('USB_D-','U3.6',(29.05,47.47),(29.75,46.77),(29.75,46.55),
          (21.25,38.05),(17.40,38.05),(16.55,37.20),'R3.1')
    track('USB_D+','U3.4',(30.95,47.47),(30.25,46.77),(30.25,46.35),
          (21.45,37.55),(18.5,37.55),(18.15,37.20),'R4.1')
    # Keep rear reference copper continuous below pair.
    R.novias.append((37,25,4.5,4.5))
    R.novias.append((54,12,2.5,2.5))
    for i in range(10):
        R.obstacles.append(('#plane',1,21+i,38+i,2,2))
    R.obstacles += [('#plane',1,18.5,37,4,2),('#plane',1,30,51.5,2,3.5)]
    R.obstacles.append(('#touch',1,30,7,12,12))
    R.obstacles.append(('PAD',0,30,7,12,12))
    for x,y in [(4,4),(4,56),(56,4),(56,56)]:
        for l in [0,1]:
            R.obstacles.append(('#mount',l,x,y,5,5))
    R.route({'GND','USB_D-','USB_D+','ESP_D-','ESP_D+'})
    # Stitch distributed returns at free grid positions nearest local bypasses.
    b,v=R.mask('GND',.25)
    def stitch(x,y):
        candidates=[]
        for dx in range(-12,13):
            for dy in range(-12,13):
                a,c=x+dx/8,y+dy/8
                if 1<a<59 and 1<c<59 and not v[index(a,c,0)]:
                    candidates.append((dx*dx+dy*dy,a,c))
        if candidates:
            _,a,c=min(candidates)
            R.vias.append(('GND',a,c))
            stamp(v,0,a,c,0,0,1.8)
    for ref,num in P:
        if ref.startswith('C') and num=='2': stitch(*P[ref,num])
    for target in [(2,34),(2,15),(30,51.25),(29,46),(31,46),(17,39),(11,36),(49,36),(54,10),(53,14),(35,23),(38,27),(20,24),(16,42),(45,45),(23,55),(35,55),(30,19),(14,18),(43,10)]:
        stitch(*target)
    for x in range(4,58,6):
        for y in range(4,58,6):
            if x>3 and y>3: stitch(x,y)
    for l in [p.F_Cu,p.B_Cu]:
        z=p.ZONE(B)
        z.SetLayer(l)
        z.SetNet(nets['GND'])
        z.SetPadConnection(p.ZONE_CONNECTION_FULL)
        z.SetLocalClearance(p.FromMM(.22))
        z.SetMinThickness(p.FromMM(.2))
        poly=z.Outline()
        poly.NewOutline()
        for a,c in [(0,0),(23,0),(23,14),(37,14),(37,0),(60,0),(60,60),(0,60)]:
            pt=xy(a,c)
            poly.Append(pt.x,pt.y)
        B.Add(z)
    label('NOVA',30,28,4)
    label('01  /  S3',30,33,1)
    label('RESET',13,54,.85)
    label('BOOT',47,54,.85)
    label('PWR',47,58,.8)
    label('USB',37,57,.9)
    label('N O V A',44,18,1.5,True)
    label('REV A   /   2026',44,20.5,.8,True)
    for i,s in enumerate(['GND','3V3','5V','RX','TX','SDA','SCL']):
        x,y=P['TP'+str(i+1),'1']
        label(s,x,y-1.9,.8,True)
    for k in range(4):
        for a in [0,90]:
            x=30+(-1 if k%2 else 1)*1.2
            y=7+(-1 if k//2 else 1)*1.2
            stroke((x,y),(x+cos(radians(a))*copysign(1.2,30-x),y+sin(radians(a))*copysign(1.2,7-y)),p.F_SilkS,.27)

