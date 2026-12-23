"""Review a byte-identical, scoped copy of the project's libraries via KiCad."""
from pathlib import Path
import hashlib, json, os, shutil, subprocess, tempfile

root=Path(__file__).resolve().parents[2]
eda=root/'hardware/v2'
src=Path(os.environ.get('KICAD10_FOOTPRINT_DIR','D:/KiCad/share/kicad/footprints'))
cli=os.environ.get('KICAD_CLI','D:/KiCad/bin/kicad-cli.exe')
stage=Path(tempfile.mkdtemp(prefix='NOVA-B-'))
def copy(p,dest):
    dest.parent.mkdir(exist_ok=True,parents=True)
    shutil.copyfile(p,dest)
    assert p.read_bytes()==dest.read_bytes()
names=('NOVA.kicad_sch','NOVA.kicad_pcb','NOVA.kicad_pro','NOVA.kicad_sym','sym-lib-table')
for name in names: copy(eda/name,stage/name)
table=(eda/'fp-lib-table').read_text(encoding='utf8')
(stage/'fp-lib-table').write_text(table.replace('KICAD10_FOOTPRINT_DIR','KIPRJMOD'),encoding='utf8')
ids=set(p['footprint'] for p in json.loads((eda/'parts.json').read_text(encoding='utf8')))
for fp in ids:
    lib,name=fp.split(':')
    rel=Path(lib+'.pretty')/(name+'.kicad_mod')
    copy((eda if lib=='NOVA' else src)/rel,stage/rel)
report=stage/'review.txt'
cmd=[cli,'pcb','drc','--schematic-parity','--output',str(report),str(stage/'NOVA.kicad_pcb')]
print('Verified library copies',len(ids),flush=True)
proc=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,check=True)
files=[]
for name in names:
    data=(stage/name).read_bytes()
    assert data==(eda/name).read_bytes(),'Source changed during run. Rerun.'
    files.append(hashlib.sha256(data).hexdigest()+'  '+name)
copy(report,eda/'drc.rpt')
(eda/'review.txt').write_text(subprocess.list2cmdline(cmd)+'\n'+proc.stdout.decode(errors='replace')+'\n'+'\n'.join(files)+'\n',encoding='utf8')
print(report.read_text(encoding='utf8')[:4500])
