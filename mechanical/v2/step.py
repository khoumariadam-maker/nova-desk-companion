"""AP214 faceted B-rep with planar surfaces in assembled coordinates."""
from solid import OUT, normal, np

def step(solids):
    lines=[]
    def add(item):
        ref=f'#{len(lines)+1}'
        lines.append(f'{ref}={item};')
        return ref
    product=add("APPLICATION_CONTEXT('automotive design')")
    add(f"APPLICATION_PROTOCOL_DEFINITION('international standard','automotive_design',2000,{product})")
    context=add(f"PRODUCT_CONTEXT('',{product},'mechanical')")
    part=add(f"PRODUCT('NOVA','NOVA V2','Fit model',({context}))")
    version=add(f"PRODUCT_DEFINITION_FORMATION('1','',{part})")
    lifecycle=add(f"PRODUCT_DEFINITION_CONTEXT('part definition',{product},'design')")
    definition=add(f"PRODUCT_DEFINITION('design','',{version},{lifecycle})")
    pds=add(f"PRODUCT_DEFINITION_SHAPE('','',{definition})")
    length=add("(LENGTH_UNIT() NAMED_UNIT(*) SI_UNIT(.MILLI.,.METRE.))")
    angle=add("(NAMED_UNIT(*) PLANE_ANGLE_UNIT() SI_UNIT($,.RADIAN.))")
    area=add("(NAMED_UNIT(*) SI_UNIT($,.STERADIAN.) SOLID_ANGLE_UNIT())")
    eps=add(f"UNCERTAINTY_MEASURE_WITH_UNIT(LENGTH_MEASURE(1.E-6),{length},'distance_accuracy_value','')")
    rep=add(f"(GEOMETRIC_REPRESENTATION_CONTEXT(3) GLOBAL_UNCERTAINTY_ASSIGNED_CONTEXT(({eps})) GLOBAL_UNIT_ASSIGNED_CONTEXT(({length},{angle},{area})) REPRESENTATION_CONTEXT('Model','3D'))")
    def vector(p):
        return '('+','.join(f'{x:.11f}'.rstrip('0') for x in p)+')'
    def direction(v):
        return add("DIRECTION('',"+vector(v/np.linalg.norm(v))+")")
    bodies=[]
    for body in solids:
        faces,points=[],{}
        for face in body.faces:
            bounds=[]
            for i,ring in enumerate(face):
                for q in ring:
                    if q not in points:
                        points[q]=add("CARTESIAN_POINT('',"+vector(q)+")")
                loop=add("POLY_LOOP('',("+','.join(points[q] for q in ring)+"))")
                bounds.append(add(("FACE_BOUND" if i else "FACE_OUTER_BOUND")+f"('',{loop},.T.)"))
            p,q=face[0][:2]
            pos=add(f"AXIS2_PLACEMENT_3D('',{points[p]},{direction(normal(face[0]))},{direction(np.array(q)-p)})")
            surface=add(f"PLANE('',{pos})")
            faces.append(add(f"FACE_SURFACE('',({','.join(bounds)}),{surface},.T.)"))
        shell=add("CLOSED_SHELL('',("+','.join(faces)+"))")
        bodies.append(add(f"FACETED_BREP('{body.name}',{shell})"))
    shape=add(f"FACETED_BREP_SHAPE_REPRESENTATION('',({','.join(bodies)}),{rep})")
    add(f"SHAPE_DEFINITION_REPRESENTATION({pds},{shape})")
    header="""ISO-10303-21;
HEADER;
FILE_DESCRIPTION(('NOVA V2 fit study'),'2;1');
FILE_NAME('awakening.step','2026-12-20T00:00:00',('NOVA'),('NOVA'),'NOVA B-rep','NOVA','');
FILE_SCHEMA(('AUTOMOTIVE_DESIGN'));
ENDSEC;
DATA;
"""
    (OUT/'awakening.step').write_text(header+'\n'.join(lines)+'\nENDSEC;\nEND-ISO-10303-21;\n',encoding='ascii')
