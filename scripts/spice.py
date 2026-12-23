"""Run the KiCad-bundled ngspice shared library in this process only."""
from pathlib import Path
import ctypes as c,os,sys,re
folder=Path(__file__).resolve().parents[1]/'hardware/simulation'
os.chdir(folder)
dll=Path(sys.argv[1] if len(sys.argv)>1 else 'D:/KiCad/bin/ngspice.dll')
if os.name=='nt':
    cookie=os.add_dll_directory(str(dll.parent))
sp=c.CDLL(str(dll))
output=[]
@c.CFUNCTYPE(c.c_int,c.c_char_p,c.c_int,c.c_void_p)
def send(line,ident,user):
    output.append(line.decode(errors='replace'))
    return 0
@c.CFUNCTYPE(c.c_int,c.c_int,c.c_bool,c.c_bool,c.c_int,c.c_void_p)
def exit_hook(code,immediate,quit,ident,data):
    output.append('exit '+str(code))
    return 0
assert sp.ngSpice_Init(send,None,exit_hook,None,None,None,None)==0
for cmd in [b'set noaskquit',b'source enable.cir',b'run']:
    sp.ngSpice_Command(cmd)
s='\n'.join(output)
print(s)
Path('enable.txt').write_text(s+'\n',encoding='utf-8')
def value(k):return float(re.search(r'\b'+k+r'\s*=\s*([0-9e+.\-]+)',s,re.I)[1])
assert abs(value('t63')-.010)<.0001
assert value('vheld')<.001
assert abs(value('trelease')-.07)<.0001
