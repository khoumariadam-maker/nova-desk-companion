"""Enforce the prototype colour/stack specification, leave net data intact."""
from pathlib import Path
board=Path(__file__).resolve().parents[1]/'hardware/kicad/NOVA.kicad_pcb'
data=board.read_text(encoding='utf8')
if '(stackup' not in data:
    data=data.replace('(setup','''(setup
        (stackup
          (layer "F.SilkS" (type "Top Silk Screen") (color "White"))
          (layer "F.Paste" (type "Top Solder Paste"))
          (layer "F.Mask" (type "Top Solder Mask") (color "Black") (thickness 0.01))
          (layer "F.Cu" (type "copper") (thickness 0.035))
          (layer "dielectric 1" (type "core") (thickness 1.51) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))
          (layer "B.Cu" (type "copper") (thickness 0.035))
          (layer "B.Mask" (type "Bottom Solder Mask") (color "Black") (thickness 0.01))
          (layer "B.Paste" (type "Bottom Solder Paste"))
          (layer "B.SilkS" (type "Bottom Silk Screen") (color "White"))
          (copper_finish "ENIG")
          (dielectric_constraints no)
        )''',1)
    board.write_text(data,encoding='utf8')

