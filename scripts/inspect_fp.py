import pcbnew as p, sys
from pathlib import Path
for q in sys.argv[1:]:
    for f in Path("D:/KiCad/share/kicad/footprints").glob(q):
        a=p.FootprintLoad(str(f.parent),f.stem)
        print(f.stem, a.GetFPID().GetLibItemName())
        for pad in a.Pads():
            print(pad.GetNumber(),p.ToMM(pad.GetPosition()),p.ToMM(pad.GetSize()))
        for g in a.GraphicalItems():
            if hasattr(g,'GetStart') and g.GetLayer() in [p.Dwgs_User,p.Cmts_User,p.F_CrtYd]:
                print(p.LayerName(g.GetLayer()),p.ToMM(g.GetStart()),p.ToMM(g.GetEnd()))
