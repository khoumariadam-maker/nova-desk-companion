"""Rebuild and check the parametric desk model without writing into V1."""
import json
from math import radians,sin,cos,hypot,degrees,atan2,pi
from solid import OUT, np, contains
import model as m
from step import step

def check(results):
    board=OUT.parents[1]/'hardware/v2/board.js'
    data=json.loads(board.read_text(encoding='utf-8-sig').split('=',1)[1].rstrip(';\n '))
    assert data['width']==data['height']==60
    refs={p['ref']:p for p in data['parts']}
    def xy(p):
        return (30-p['x'],m.board_y-30+p['y'])
    found={xy(refs[f'H{i}']) for i in range(1,5)}
    assert found==set(m.pcb_mounts)
    usb=refs['J1']
    assert abs(xy(usb)[0]) + usb['w']/2 < 9
    assert m.D/2-m.wall-(m.board_y+30) > 0
    stack=m.H-m.wall-12.6
    assert stack>=15
    # Conservative rectangular envelope of the head relative to the yoke.
    tilt=np.deg2rad(np.linspace(-m.tilt_limit,m.tilt_limit,401))
    drop=np.max(np.cos(tilt)*m.HH/2+abs(np.sin(tilt))*m.HD/2)
    clearance=m.pivot-m.beam_top-drop
    assert clearance>2 and m.gap>=2 and m.beam_bottom-m.H>=5
    cable=next(s for s in m.base() if s.name=='deck')
    slot=next(loop for loop in cable.faces[1][1:] if len(loop)==82)
    path=[(x,y) for x,y,z in slot]
    for a in np.deg2rad(np.linspace(-m.yaw_limit,m.yaw_limit,161)):
        for t in np.linspace(0,2*pi,32,endpoint=False):
            assert contains((-26*cos(a)+3*cos(t),m.pan-26*sin(a)+3*sin(t)),path)
    # Rigid stop pin centre travel to first nominal contact with each end.
    from math import asin
    pan_stop=48-degrees(asin(1/31))
    tilt_stop=32-degrees(asin(1/8.4))
    assert m.yaw_limit+3<pan_stop<50 and m.tilt_limit+3<tilt_stop<30
    # Density, accessory mass, load offsets and payload are design assumptions.
    def grams(names):
        return 1.24e-3*sum(results[n]['volume_mm3'] for n in names.split())
    head=grams('head mask camera upper lower')+40
    fork=grams('beam left right idler')+8
    base=grams('base deck pan_saddle')+45
    total=head+fork+base
    zg=(head*(m.pivot+10)+fork*70+base*20)/total
    radial=(head*(abs(m.pan)+10)+fork*abs(m.pan)+base*8)/total
    edge=min(m.W,m.D)/2-5-radial
    assert edge>0
    return dict(board_mounts_mm=sorted(found),pcb_headroom_mm=stack,
                pcb_rear_gap_mm=round(m.D/2-m.wall-m.board_y-30,2),
                pan_stop_deg=round(pan_stop,2),tilt_stop_deg=round(tilt_stop,2),
                tilt_min_gap_mm=round(float(clearance),3),tilt_samples=401,
                cable_circle_checks=161*32,pan_radius_mm=26,cable_radius_mm=3,
                modeled_head_g=round(head,2),modeled_total_without_plinth_g=round(total,2),
                assumed_max_z_cg_mm=round(zg,2),assumed_min_support_margin_mm=round(edge,2),
                static_tip_angle_deg=round(degrees(atan2(edge,zg)),2),
                tilt_static_kgf_cm=round(head*.001,3),
                pan_inertia_torque_Nm=round((head+fork)*.001*.065**2*radians(400),5))

if __name__=='__main__':
    solids=m.model()
    results={}
    for body in solids:
        details=body.export()
        details['bounds_mm']=np.round(np.array(details['bounds_mm'],float),4).tolist()
        results[body.name]=details
        print(body.name,details['triangles'],'triangles / paired edges / positive volume')
    step(solids)
    stats=check(results)
    print(stats)
    out={'analysis':stats,'solids':results}
    (OUT/'checks.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8')
