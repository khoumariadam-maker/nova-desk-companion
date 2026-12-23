"""Reuse Rev A symbols and circuits, extend to Rev B. Use system Python."""
from pathlib import Path
import csv, json, os, shutil, subprocess, sys

root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'scripts'))
import schematic as s
base=root/'hardware/kicad'
out=root/'hardware/v2'
cli=os.environ.get('KICAD_CLI','D:/KiCad/bin/kicad-cli.exe')
out.mkdir(exist_ok=True)
for name in ['sym-lib-table','NOVA.kicad_pro','NOVA.pretty/Touch.kicad_mod']:
    (out/name).parent.mkdir(exist_ok=True)
    shutil.copyfile(base/name,out/name)
table=(base/'fp-lib-table').read_text()
entry=next(line for line in table.splitlines() if 'PinHeader_2.54mm' in line)
(out/'fp-lib-table').write_text(table.replace(entry,entry+'\n'+entry.replace('2.54mm','1.27mm')))

P=s.P
P['U1'].update(mpn='ESP32-S3-WROOM-1-N16R8',description='16 MB flash, 8 MB octal PSRAM, PCB antenna',
               url='https://documentation.espressif.com/esp32-s3-wroom-1_wroom-1u_datasheet_en.pdf')
signals={
    5:'PAN',6:'TILT',7:'BCLK',8:'WS',11:'MIC_DATA',23:'AMP_DATA',
    18:'D0',19:'D1',20:'D2',21:'D3',22:'D4',24:'D5',25:'D6',31:'D7',
    32:'PCLK',33:'HREF',34:'VSYNC',35:'XCLK',38:'SIOC',39:'SIOD'}
for i,name in signals.items():
    assert P['U1']['pins'][str(i)] is None
    P['U1']['pins'][str(i)]=name

def header(ref,name,nets,detail,pitch='1.27'):
    nets=nets.split()
    n=len(nets)
    fine=pitch=='1.27'
    P[ref]=dict(ref=ref,value=name,mpn=f'M50-353{n:02}42' if fine else '',
                footprint=f'Connector_PinHeader_{pitch}mm:PinHeader_1x{n:02}_P{pitch}mm_Vertical',
                description=detail,
                url='https://cdn.harwin.com/pdfs/Harwin_PC_PCB_Connectors.pdf#page=25' if fine else '',
                pins={str(i+1):net for i,net in enumerate(nets)})
header('J3','CAM CTRL','SIOD SIOC GND XCLK VSYNC HREF PCLK GND D7 +3V3','3.3 V DVP adapter with SCCB pull-ups')
header('J4','CAM DATA','D6 D5 GND D4 D3 D2 D1 D0 GND GND','3.3 V DVP adapter, D0 is least significant')
header('J5','AUDIO','GND BCLK WS MIC_DATA AMP_DATA +3V3','3.3 V I2S mic, amp needs separate power and common return')
header('J6','SERVO CTRL','GND PAN TILT','Signal only to external inhibited servo buffer. No direct servo connection.','2.54')
header('J7','AUX I2C','GND +3V3 SCL SDA','3.3 V sensor chain, verify module pull-ups','2.54')
header('J8','CHEEKS','GND +5V RGB_IN','Remote pixels replace D1 and D2. Observe 5 V source restrictions.','2.54')
for ref,n in [('R15','PAN'),('R16','TILT')]:
    P[ref]=dict(P['R10'],ref=ref,description='Weak bias, external hardware inhibit mandatory',pins={'1':n,'2':'GND'})
(out/'parts.json').write_text(json.dumps(list(P.values()),indent=2),encoding='utf8')
with (out/'NOVA.csv').open('w',encoding='utf8',newline='') as f:
    w=csv.DictWriter(f,fieldnames='ref qty value mpn footprint description url'.split(),extrasaction='ignore')
    w.writeheader()
    for ref,c in P.items(): w.writerow(dict(c,qty=int(not ref.startswith(('TP','E','H')))))
P['#FLG01']=dict(value='PWR_FLAG',pins={'1':'+5V'},mpn='',footprint='',url='',description='Fused USB rail source')
s.build()
s.section(320,22,71,91,'09     VISION    /    DVP + SCCB')
s.place('J3',355,40)
s.place('J4',355,66)
s.section(320,116,71,70,'10     SENSORS   /   MEDIA')
s.place('J5',355,131)
s.row(151.5,(338,'J7'),(373,'J8'))
s.section(394,22,58,91,'11     ACTUATION   /   LOGIC')
s.place('J6',423,37.5)
s.place('R15',423,56)
s.place('R16',423,68)
s.section(394,116,58,70,'12     ENGINEERING HOLD')
for x,y,msg in [
 (324,83,'Separate camera control bus. Adapter provides|pull-ups, level matching and local bypass.|Qualify clocks and flex before fitting.|D0 = least significant. GND on both headers.'),
 (324,164,'Microphone only on 3V3. Power amp separately.|J7 shares pull-ups with OLED, IMU and BME.|J8 remote pixels replace D1 and D2.|Observe USB current and voltage limits.'),
 (398,81,'Signals only. Never fit a servo|on J6. Require an external driver|with default-off hardware inhibit|and separate motor supply.|Reset bias alone is insufficient.'),
 (398,130,'Unqualified bench draft.|No battery input or charging.|No servo supply on this PCB.|Do not power modules or USB|until current, thermal budget|and inrush have been qualified.|All GPIO assignments are|candidates pending bench checks.')]:
    for i,t in enumerate(msg.split('|')): s.note(x,y+5*i,t)
assert s.fitted==set(P)
def symbols(prefix=''):
    return '\n'.join(f'(symbol "{prefix}{name}" {body}' for name,body in s.lib.items())
(out/'NOVA.kicad_sym').write_text(f'(kicad_symbol_lib (version 20231120)(generator "nova")\n{symbols()}\n)\n',encoding='utf8')
sch=f'''(kicad_sch (version 20231120)(generator "nova")
(uuid "{s.uid("root")}") (paper "A2")
(title_block (title "NOVA   /   Awakening interface carrier")(date "2026-12-20")(rev "B DRAFT")
(company "NOVA Engineering")(comment 1 "Unqualified candidate - no fabrication release"))
(lib_symbols {symbols('NOVA:')})
'''+'\n'.join(s.sheet)+'\n(sheet_instances (path "/" (page "1")))\n)\n'
sch=sch.replace('REV A    /','REV B    /').replace('03     ESP32-S3   /   N8','03     ESP32-S3   /   N16R8').replace('01     +     Desktop companion','02     +     Awakening')
(out/'NOVA.kicad_sch').write_text(sch,encoding='utf8')
for cmd in ['erc -o erc.rpt','export pdf -o NOVA.pdf','export netlist -o NOVA.net','export netlist --format kicadxml -o NOVA.xml','export svg -o ./']:
    result=subprocess.run([cli,'sch',*cmd.split(),'NOVA.kicad_sch'],cwd=out,capture_output=True)
    print(cmd,result.returncode,result.stdout.decode(errors='replace')[-200:])
    result.check_returncode()
print((out/'erc.rpt').read_text(encoding='utf8')[:1200])
