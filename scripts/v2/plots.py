"""Generate review artifacts, never a manufacturing release."""
from pathlib import Path
import os, subprocess
from concurrent.futures import ThreadPoolExecutor

root=Path(__file__).resolve().parents[2]/'hardware/v2'
cli=os.environ.get('KICAD_CLI','D:/KiCad/bin/kicad-cli.exe')
(root/'DRAFT').mkdir(exist_ok=True)
jobs=[
 'export gerbers --output DRAFT/ --no-protel-ext --subtract-soldermask --layers F.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,F.Paste,B.Paste,Edge.Cuts',
 'export drill --format excellon --excellon-separate-th --output DRAFT/',
 'export pos --format csv --units mm --side both --output DRAFT/placement.csv',
 'render --side top --use-board-stackup-colors --zoom 0.8 --rotate -25,10,10 --width 710 --height 620 --quality basic --output carrier.png'
]
for side in 'FB':
    for name,layer in [('assembly','Fab'),('copper','Cu'),('surface','Mask,Silkscreen')]:
        layers=','.join(side+'.'+a for a in layer.split(','))+',Edge.Cuts'
        mirror='--mirror ' if side=='B' else ''
        jobs.append(f'export svg --mode-single --page-size-mode 2 --exclude-drawing-sheet --layers {layers} {mirror}--output {side}-{name}.svg')
def run(job):
    p=subprocess.run([cli,'pcb',*job.split(),'NOVA.kicad_pcb'],cwd=root,capture_output=True)
    return p.returncode,job+'\n'+(p.stdout+p.stderr).decode(errors='replace')+'\nExit '+str(p.returncode)+'\n'
with ThreadPoolExecutor(max_workers=2) as pool:
    results=list(pool.map(run,jobs))
(root/'plot-log.txt').write_text('\n'.join(log for code,log in results),encoding='utf8')
for code,log in results:
    if code: print(log)
assert all(code==0 for code,log in results)
print(len(jobs),'KiCad exports completed')
