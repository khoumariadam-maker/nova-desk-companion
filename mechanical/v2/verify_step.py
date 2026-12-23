"""Use KiCad's OCC translator to re-import the mechanical assembly.
The geometry host supplies the model reference the CLI requires.
No project PCB is opened. Output stays in __pycache__.
"""
from pathlib import Path
import subprocess, sys, re

root=Path(__file__).resolve().parent
cache=root/'__pycache__'
cache.mkdir(exist_ok=True)
fixture=cache/'translator-host.kicad_pcb'
output=cache/'translated.step'
fixture.write_text("""(kicad_pcb
(version 20260206) (generator "pcbnew")
(general (thickness 1.6))
(layers (0 "F.Cu" signal) (2 "B.Cu" signal) (25 "Edge.Cuts" user))
(footprint "Model" (layer "F.Cu") (at 0 0)
 (property "Reference" "A1" (at 0 0) (layer "F.SilkS"))
 (model "${KIPRJMOD}/../awakening.step"
    (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0))))
(gr_rect (start -1 -1) (end 1 1) (stroke (width 0.05) (type solid))
 (fill no) (layer "Edge.Cuts")))""", encoding='ascii')
exe=sys.argv[1] if len(sys.argv)>1 else 'D:/KiCad/bin/kicad-cli.exe'
cmd=[exe,'pcb','export','step','--force','--no-board-body','--output',str(output),str(fixture)]
run=subprocess.run(cmd,capture_output=True,text=True,errors='replace')
print(run.stdout,run.stderr)
run.check_returncode()
text=output.read_text(encoding='ascii',errors='replace')
expected=(root/'awakening.step').read_text().count('FACETED_BREP(')
actual=len(re.findall(r'=\s*(?:FACETED_BREP|MANIFOLD_SOLID_BREP)\s*\(',text))
print(f'Source solids {expected}. KiCad STEP re-export solids {actual}.')
assert actual==expected and actual>0
(root/'step-check.txt').write_text(f"KiCad geometry-only import and re-export\n{run.stdout}\nSource solids {expected}. Re-export solids {actual}.\n",encoding='utf8')

# The geometry host places both objects at the same assembly origin.
# The 1.615 mm host placement offset is common to both model instances.
pcb=root.parents[1]/'hardware/v2/NOVA.step'
if pcb.exists():
    fixture2=cache/'assembly-host.kicad_pcb'
    combined=root/'assembly.step'
    # Rotate the PCB through 180° to put the USB connector at +Y.
    insert="""(footprint "Board" (layer "F.Cu") (at 0 0)
 (property "Reference" "A2" (at 0 0) (layer "F.SilkS"))
 (model "BOARD_PATH"
    (offset (xyz 0 17 11)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 180))))"""
    text=fixture.read_text().replace('(gr_rect',insert.replace('BOARD_PATH',pcb.as_posix())+'\n(gr_rect')
    fixture2.write_text(text,encoding='utf8')
    cmd[-2:]=[str(combined),str(fixture2)]
    run=subprocess.run(cmd,capture_output=True,text=True,errors='replace')
    print(run.stdout,run.stderr)
    run.check_returncode()
    text=combined.read_text(encoding='ascii',errors='replace')
    count=len(re.findall(r'=\s*(?:FACETED_BREP|MANIFOLD_SOLID_BREP)\s*\(',text))
    assert count>actual
    with (root/'step-check.txt').open('a',encoding='utf8') as log:
        log.write(f"With Rev B PCB, {count} solid definitions in the assembly STEP.\n")
