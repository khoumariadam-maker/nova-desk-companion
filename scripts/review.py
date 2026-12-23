"""KiCad DRC with an isolated copy of only the libraries used by this project.
The complete installed footprint tree is expensive to scan on this workstation.
Project, schematic, PCB, footprints, rules and symbols remain byte-identical.
"""
from pathlib import Path
import hashlib, json, os, shutil, subprocess, tempfile
root=Path(__file__).resolve().parents[1]
eda=root/'hardware/kicad'
docs=root/'docs'
src=Path(os.environ.get('KICAD10_FOOTPRINT_DIR','D:/KiCad/share/kicad/footprints'))
cli=os.environ.get('KICAD_CLI','D:/KiCad/bin/kicad-cli.exe')
stage=Path(tempfile.mkdtemp(prefix='NOVA-Review-'))
def copy(p,dest):
    dest.parent.mkdir(exist_ok=True,parents=True)
    shutil.copyfile(p,dest)
    assert p.read_bytes()==dest.read_bytes()
for name in ('NOVA.kicad_sch','NOVA.kicad_pcb','NOVA.kicad_pro','NOVA.kicad_sym','sym-lib-table'):
    copy(eda/name,stage/name)
table=(eda/'fp-lib-table').read_text(encoding='utf8')
(stage/'fp-lib-table').write_text(table.replace('${KICAD10_FOOTPRINT_DIR}','${KIPRJMOD}'),encoding='utf8')
ids=set(p['footprint'] for p in json.loads((root/'hardware/bom/parts.json').read_text(encoding='utf8')))
for fp in ids:
    lib,name=fp.split(':')
    rel=Path(lib+'.pretty')/(name+'.kicad_mod')
    copy((eda if lib=='NOVA' else src)/rel,stage/rel)
report=stage/'review.txt'
cmd=[cli,'pcb','drc','--schematic-parity','--output',str(report),str(stage/'NOVA.kicad_pcb')]
print('Verified',len(ids),'land patterns. Running',cmd,flush=True)
proc=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,check=True)
evidence=proc.stdout.decode(errors='replace')
print(evidence,flush=True)
files=[]
for name in ('NOVA.kicad_sch','NOVA.kicad_pcb','NOVA.kicad_pro'):
    data=(stage/name).read_bytes()
    assert data==(eda/name).read_bytes(),'Source changed during run. Rerun.'
    files.append(hashlib.sha256(data).hexdigest()+'  '+name)
copy(report,docs/'review-drc.txt')
(docs/'review-inputs.txt').write_text(subprocess.list2cmdline(cmd)+'\n'+evidence+'\n'+'\n'.join(files)+'\n',encoding='utf8')
print(report.read_text(encoding='utf8')[:2500])
