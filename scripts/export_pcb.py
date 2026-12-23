"""Regenerate draft outputs with KiCad 10 CLI. Does not modify the project."""
from pathlib import Path
from subprocess import run,list2cmdline
import os,sys

root=Path(__file__).resolve().parents[1]
os.chdir(root)
cli=os.environ.get('KICAD_CLI','D:/KiCad/bin/kicad-cli.exe')
pcb='hardware/kicad/NOVA.kicad_pcb'
out='hardware/manufacturing/DRAFT/'
view='hardware/previews/'
Path(out).mkdir(exist_ok=True,parents=True)
log=Path('docs/pcb-plots-export.txt' if '--plots-only' in sys.argv else 'docs/pcb-export.txt').open('w',encoding='utf8')
failures=[]
from concurrent.futures import ThreadPoolExecutor
jobs=[]
def call(*args):
    jobs.append(args)
def execute(args):
    cmd=[cli,'pcb',*args,pcb]
    print(list2cmdline(cmd),flush=True)
    result=run(cmd,stdout=-1,stderr=-2)
    print(list2cmdline(cmd),result.stdout.decode(errors='replace'),'Exit',result.returncode,file=log,flush=True)
    if result.returncode:
        print(result.stdout.decode(errors='replace'))
        failures.append(args)
call('drc','--schematic-parity','--output','docs/pcb-parity.txt')
call('export','gerbers','--output',out,'--no-protel-ext','--subtract-soldermask','--layers','F.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,F.Paste,B.Paste,Edge.Cuts')
call('export','drill','--format','excellon','--excellon-separate-th','--output',out)
call('export','pos','--format','csv','--units','mm','--side','both','--smd-only','--output',out+'placement.csv')
for side,file in [('F','front'),('B','back')]:
    for suffix,layers in [('','Mask,Silkscreen'),('-copper','Cu'),('-assembly','Fab')]:
        names=','.join(side+'.'+name for name in layers.split(','))+',Edge.Cuts'
        call('export','svg','--mode-single','--page-size-mode','2','--exclude-drawing-sheet','--layers',names,*(['--mirror'] if side=='B' else []),'--output',f'{view}pcb-{file}{suffix}.svg')
for side,file in [('top','front'),('bottom','back')]:
    call('render','--side',side,'--use-board-stackup-colors','--rotate','-25,10,10','--width','1200','--height','1100','--quality','basic','--output',f'{view}pcb-{file}-3d.png')
if '--plots-only' in sys.argv:
    jobs=[a for a in jobs if a[0]=='export']
with ThreadPoolExecutor(max_workers=3) as pool: list(pool.map(execute,jobs))
if failures: sys.exit('Failed commands: '+str(failures))


