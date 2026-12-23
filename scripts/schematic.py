"""Generate NOVA's A3 schematic, local symbols and BOM from hardware/bom/parts.json."""
from pathlib import Path
import csv, json, re, uuid

HW = Path(__file__).resolve().parents[1]/'hardware'
K = HW/'kicad'
P = {c['ref']: c for c in json.loads((HW/'bom'/'parts.json').read_text())}
def uid(key):
    return str(uuid.uuid5(uuid.NAMESPACE_URL,'nova/'+key))

def mm(u):
    return f'{u*1.27:.4f}'.rstrip('0').rstrip('.')

def at(x,y,a=0):
    return f'(at {mm(x)} {mm(y)} {a})'

def fx(size=.90,justify='',hide=False,bold=False):
    return (f'(effects (font (size {mm(size)} {mm(size)})'
            + (' (bold yes)' if bold else '') + ')'
            + (f'(justify {justify})' if justify else '') + (' hide' if hide else '') + ')')

def prop(key,val,x,y,hidden=False):
    return f'(property "{key}" "{val}" {at(x,y)} {fx(.91,hide=hidden,bold=key=="Reference")})'

def pin_data(ref,c):
    """Give each pin a role, independently of its net assignment."""
    pinlist={
        'U1':'GND 3V3 EN IO4 IO5 IO6 IO7 IO15 IO16 IO17 IO18 IO8 IO19/D- IO20/D+ IO3 IO46 IO9 IO10 IO11 IO12 IO13 IO14 IO21 IO47 IO48 IO45 IO0 IO35 IO36 IO37 IO38 IO39 IO40 IO41 IO42 RXD0 TXD0 IO2 IO1 GND EP',
        'U2':'GND OUT IN',
        'U3':'IO1 GND IO2 IO2 VBUS IO1',
        'U4':'CLKIN NC NC NC NC AUX_DA AUX_CL VLOGIC AD0 REGOUT FSYNC INT VDD NC NC NC NC GND RESV CPOUT RESV RESV SCL SDA',
        'U5':'GND CSB SDI SCK SDO VDDIO GND VDD',
        'U6':'~{OE} A GND Y VCC',
        'J1':'GND VBUS CC1 D+ D- SBU1 VBUS GND GND VBUS CC2 D+ D- SBU2 VBUS GND SHELL',
        'J2':'GND VCC SCL SDA',
        'D1':'VDD DOUT VSS DIN','D2':'VDD DOUT VSS DIN'
    }
    funcs=pinlist.get(ref,'').split()
    if funcs:
        assert len(funcs)==len(c['pins']), ref
    for i,(number,net) in enumerate(c['pins'].items()):
        name=funcs[i] if funcs else '~'
        kind='passive'
        if ref=='U1':
            kind={'1':'power_in','2':'power_in','3':'input','40':'power_in','41':'power_in',
                  '36':'input','37':'output','16':'input'}.get(number,'bidirectional')
        if ref=='U2':
            kind='power_out' if number=='2' else 'power_in'
        if ref=='U3' and name in ('VBUS','GND'):
            kind='power_in'
        if ref=='U4':
            kind=('no_connect' if name in ('NC','RESV') else
                  'power_in' if name in ('VDD','VLOGIC','GND') else
                  'output' if name in ('REGOUT','INT','CPOUT') else
                  'bidirectional' if name in ('SDA','AUX_DA') else 'input')
        if ref=='U5':
            kind=['power_in','input','bidirectional','input','input','power_in','power_in','power_in'][i]  # SDO is a strap input in I2C mode
        if ref=='U6':
            kind=['input','input','power_in','tri_state','power_in'][i]
        if ref in ('D1','D2'):
            kind=['power_in','output','power_in','input'][i]
        if ref=='J1' and number in ('A4','A1'):
            # External power enters from the USB-C source at this connector.
            kind='power_out'
        if ref=='#FLG01':
            kind='power_out'
        yield number,name,net,kind

sheet=[]
lib={}
fitted=set()
def line(points,w=.25):
    return '(polyline (pts '+' '.join(f'(xy {mm(x)} {mm(y)})' for x,y in points)+f') (stroke (width {w})(type default))(fill (type none)))'

def circle(x,y,r):
    return f'(circle (center {mm(x)} {mm(y)})(radius {mm(r)})(stroke (width 0.23)(type default))(fill (type none)))'

def rect(x,y,X,Y):
    return f'(rectangle (start {mm(x)} {mm(y)})(end {mm(X)} {mm(Y)})(stroke (width 0.25)(type default))(fill (type background)))'

def place(ref,x,y):
    assert ref not in fitted
    fitted.add(ref)
    c=P[ref]
    pins=list(pin_data(ref,c))
    prefix=re.sub(r'\d+$','',ref)
    block=ref in ('D1','D2') or prefix in ('U','J')
    name=ref+'_'+re.sub('[^a-zA-Z0-9-]','_',c['value']) if block else prefix
    schemonly=ref.startswith('#')
    in_bom='no' if prefix in ('#FLG','H','TP','E') else 'yes'
    in_board='no' if schemonly else 'yes'
    properties=[
        ('Reference',ref),('Value',c['value']),('Footprint',c['footprint']),
        ('Datasheet',c['url']),('Description',c['description']),('MPN',c['mpn'])
    ]
    settings=f'(exclude_from_sim no)(in_bom {in_bom})(on_board {in_board})'
    definition=f'(pin_names (offset 0.85)){settings}' if block else f'(pin_numbers hide)(pin_names (offset 0) hide){settings}'
    definition+=prop('Reference',prefix,0,3)+prop('Value',name,0,-3)
    graphics=''
    places=[]
    val_offset=2.3
    ref_offset=-2.4
    if block:
        count=(len(pins)+1)//2
        w=10 if ref=='U1' else 9 if ref in ('U4','J1') else 7
        spacing=2 if count>=9 else 3
        h=(count-1)*spacing/2+1.6
        val_offset=h+1.6
        ref_offset=-h-1.6
        graphics=rect(-w,h,w,-h)
        for i in range(len(pins)):
            left=i<count
            j=i if left else len(pins)-1-i
            places.append((-(w+3) if left else w+3,(count-1)*spacing/2-j*spacing,3))
    elif prefix=='H':
        graphics=circle(0,0,1.15)+circle(0,0,.65)
        val_offset=None
    elif prefix in ('TP','E','#FLG'):
        graphics=(circle(0,0,.65) if prefix=='TP' else rect(-1,1,1,-1) if prefix=='E'
                  else line([(-1,0),(0,.6),(1,0),(0,-.6),(-1,0)]))
        places=[(-3,0,2.35 if prefix=='TP' else 2)]
        val_offset=None if prefix=='TP' else val_offset
    else:
        gap=1.6
        if prefix in ('R','F'):
            graphics=rect(-gap,.65,gap,-.65)
            if prefix=='F':
                graphics+=line([(-gap,0),(gap,0)])+line([(-1,-.9),(.85,.9)])
        elif prefix=='C':
            gap=.35
            graphics=line([(-gap,-1),(-gap,1)],.45)+line([(gap,-1),(gap,1)],.45)
        elif prefix=='SW':
            graphics=line([(-gap,0),(gap,1.25)])+circle(-gap,0,.19)+circle(gap,0,.19)
        elif prefix=='D':
            gap=1
            graphics=line([(-1,-1),(-1,1)])+line([(-1,0),(1,1),(1,-1),(-1,0)])
            for dx in (0,1):
                graphics+=line([(dx-.8,.9),(dx-1.7,1.8),(dx-1.3,1.8)])
            ref_offset=-3.2
        elif prefix=='BZ':
            gap=1
            graphics=rect(-1,1,1,-1)+line([(-1,1),(-1.65,1.7),(1.65,1.7),(1,1)])
            ref_offset=-3.2
        else:
            raise ValueError(ref)
        places=[(-4,0,4-gap),(4,0,4-gap)]
    definition+=f'(symbol "{name}_0_1" {graphics})(symbol "{name}_1_1" '
    instance=f'(symbol (lib_id "NOVA:{name}") {at(x,y)} (unit 1){settings}(dnp no)(uuid "{uid(ref)}")'
    for i,(key,val) in enumerate(properties):
        hidden=i>1 or i==1 and val_offset is None or i==0 and schemonly
        instance+=prop(key,val,x,y+(ref_offset if i==0 else (val_offset or 0)),hidden)
    for (num,func,net,role),(dx,dy,length) in zip(pins,places,strict=True):
        a=0 if dx<0 else 180
        definition+=f'(pin {role} line {at(dx,dy,a)} (length {mm(length)})(name "{func}" {fx(.87)})(number "{num}" {fx(.78)}))'
        instance+=f'(pin "{num}" (uuid "{uid(ref+"/"+num)}"))'
        X=x+dx
        Y=y-dy
        if net is None:
            sheet.append(f'(no_connect (at {mm(X)} {mm(Y)}) (uuid "{uid(ref+"/nc"+num)}"))')
        else:
            L=X+(-2 if dx<0 else 2)
            sheet.append(f'(wire (pts (xy {mm(X)} {mm(Y)})(xy {mm(L)} {mm(Y)}))(stroke (width 0)(type default))(uuid "{uid(ref+"/wire"+num)}"))')
            sheet.append(f'(global_label "{net}" (shape passive) {at(L,Y,180-a)} {fx(.82,"right" if dx<0 else "left")} (uuid "{uid(ref+"/net"+num)}"))')
    definition+='))'
    if name in lib: assert lib[name]==definition
    lib[name]=definition
    sheet.append(instance+f'(instances (project "NOVA" (path "/{uid("root")}"(reference "{ref}")(unit 1)))))')

def note(x,y,msg,size=.88,bold=False):
    sheet.append(f'(text "{msg}" {at(x,y)} {fx(size,"left",bold=bold)} (uuid "{uid("note/"+msg)}"))')

def section(x,y,w,h,title):
    sheet.append(f'(rectangle (start {mm(x)} {mm(y)})(end {mm(x+w)} {mm(y+h)})(stroke (width 0.16)(type solid)(color 104 139 165 1))(fill (type none))(uuid "{uid(title)}"))')
    note(x+3,y+4,title,1.24,True)

def row(y,*pairs):
    for x,ref in pairs: place(ref,x,y)

def build():
    note(15,16,'N O V A     /     01     +     Desktop companion',2.3,True)
    note(209,16,'REV A    /    CANDIDATE CIRCUIT     +     USB 2.0 FS     +     I2C 400 kHz',1.1,True)
    section(14,22,72,91,'01     USB-C   /   SINK + DATA')
    place('J1',50,42)
    row(60,(32,'R1'),(67,'R2'))
    place('U3',50,76)
    row(91,(32,'R3'),(67,'R4'))
    note(18,102,'Rd on both CC pins. Mate both sets of D+/D- pads.')
    note(18,106,'ESD array by J1. Match pair through R3 / R4 at U1.')
    section(14,116,72,100,'02     POWER   /   5 V TO 3V3')
    row(128,(32,'F1'),(68,'#FLG01'))
    place('U2',50,145.5)
    row(161,(32,'C1'),(67,'C2'))
    row(174,(32,'C3'),(67,'C4'))
    row(188,(32,'R14'),(67,'D3'))
    note(18,199,'C1 / C2 at U2. C3 / C4 at U1. Tab is +3V3.')
    note(18,204,'Use a current-limited 5 V source for bring-up.')
    note(18,209,'Verify input inrush and regulator temperature.')
    section(89,22,76,91,'03     ESP32-S3   /   N8')
    place('U1',127,57)
    row(91,(109,'R9'),(148,'E1'))
    note(93,102,'GPIO4 / TOUCH4. Keep the pad behind insulation.')
    note(93,106,'Keep the antenna end clear on every layer.')
    section(89,116,76,100,'04     STARTUP   /   DEBUG')
    row(128,(109,'R5'),(146,'R6'))
    row(139,(109,'SW1'),(146,'SW2'))
    place('C5',109,150)
    note(130,149,'Hold BOOT, tap RESET,')
    note(130,152,'then release BOOT.')
    note(93,160,'3.3 V logic only. TX / RX named at the MCU.')
    row(168,(109,'TP1'),(132,'TP2'),(154,'TP3'))
    row(178,(109,'TP4'),(132,'TP5'))
    row(188,(109,'TP6'),(132,'TP7'))
    note(93,198,'Mounting   /   M2 clearance',.95,True)
    row(207,(102,'H1'),(119,'H2'),(136,'H3'),(153,'H4'))
    section(168,22,76,91,'05     MOTION   /   0x68')
    place('U4',206,46)
    row(70,(188,'C6'),(225,'C7'))
    row(82,(188,'C8'),(225,'C9'))
    note(172,94,'C6 / VDD     C7 / VLOGIC     C8 / REGOUT')
    note(172,99,'C9 / CPOUT    2.2 nF X7R, 50 V')
    note(172,106,'Poll via I2C. AD0, CLKIN and FSYNC tied low.')
    section(168,116,76,70,'06     CLIMATE + DISPLAY   /   I2C')
    place('U5',206,132.5)
    row(147,(188,'C10'),(225,'C11'))
    row(157,(188,'R7'),(225,'R8'))
    place('J2',190,170.5)
    place('C15',229,171)
    note(172,181,'BME280 0x76   /   SSD1306 0x3C, GND first')
    section(247,22,69,91,'07     LIGHT   /   GRB 800 kHz')
    place('U6',281,37)
    row(51,(264,'R10'),(299,'C12'))
    place('R11',281,61)
    place('D1',271,74.5)
    place('C13',302,75)
    place('D2',271,92.5)
    place('C14',302,93)
    note(251,106,'Use 5 V buffer. DIN is pin 4 on both LEDs.')
    section(247,116,69,70,'08     SOUND   /   PASSIVE PIEZO')
    place('R12',281,130)
    place('BZ1',281,143)
    place('R13',281,155)
    note(251,167,'GPIO17 square wave, series current limit.')
    note(251,172,'Use a capacitive sounder only.')
    note(251,177,'R13 discharges it during reset.')

if __name__=='__main__':
    with (HW/'bom'/'NOVA.csv').open('w',encoding='utf-8',newline='') as out:
        fields='ref qty value mpn footprint description url'.split()
        writer=csv.DictWriter(out,fieldnames=fields,extrasaction='ignore')
        writer.writeheader()
        for ref,c in P.items():
            writer.writerow(dict(c,qty=0 if ref.startswith(('TP','E','H')) else 1))
    P['#FLG01']=dict(value='PWR_FLAG',pins={'1':'+5V'},mpn='',footprint='',url='',description='Fused USB rail source')
    build()
    assert fitted==set(P),set(P)-fitted
    def symbols(prefix=''):
        return '\n'.join(f'(symbol "{prefix}{name}" {body}' for name,body in lib.items())
    (K/'NOVA.kicad_sym').write_text(f'(kicad_symbol_lib (version 20231120)(generator "nova")\n{symbols()}\n)\n',encoding='utf-8')
    (K/'sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name "NOVA")(type "KiCad")(uri "$'+'{KIPRJMOD}/NOVA.kicad_sym")(options "")(descr "NOVA symbols")))\n')
    sch=f'''(kicad_sch (version 20231120)(generator "nova")
(uuid "{uid("root")}") (paper "A3")
(title_block (title "NOVA   /   Desktop companion")(date "2026-12-19")(rev "A DRAFT")
(company "NOVA Engineering")(comment 1 "Candidate design - laboratory evaluation only"))
(lib_symbols {symbols('NOVA:')})
'''+'\n'.join(sheet)+'\n(sheet_instances (path "/" (page "1")))\n)\n'
    assert sch.count('(')==sch.count(')'),sch.count('(')-sch.count(')')
    (K/'NOVA.kicad_sch').write_text(sch,encoding='utf-8')
    print(f'{len(fitted)-1} references, {len(lib)} local library definitions')
