"""Build a display-only copy. Run with Python 3 from any directory."""
from pathlib import Path
import sys
import shutil

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "review"))
from sexpr import parse, children, child, prop

out = here / "preview-3d"
out.mkdir(exist_ok=True)
library = Path.home() / "Documents/KiCad/9.0/3rdparty/3dmodels/com_github_perigoso_keyswitch-kicad-library/3d-library.3dshapes"
switches = ["SW_Hotswap_Kailh_MX.wrl", "SW_Cherry_MX_Plate.wrl"]
for name in switches:
    shutil.copyfile(library / name, out / name)

# Simplified visual models in mm. VRML uses units of 0.1 inch.
shapes = []
black = ".06 .08 .10"
gold = ".87 .65 .22"
metal = ".68 .72 .76"
white = ".95 .93 .83"

def box(color, x, y, z, w, d, h):
    points = []
    for c in (z, z+h):
        for a,b in [(-1,-1),(1,-1),(1,1),(-1,1)]:
            points.append(" ".join(f"{n/2.54:.6f}" for n in (x+a*w/2,y+b*d/2,c)))
    shapes.append(f"""Shape {{
 appearance Appearance {{ material Material {{ diffuseColor {color} }} }}
 geometry IndexedFaceSet {{
 coord Coordinate {{ point [ {', '.join(points)} ] }}
 coordIndex [ 3,2,1,0,-1, 4,5,6,7,-1, 0,1,5,4,-1, 1,2,6,5,-1, 2,3,7,6,-1, 3,0,4,7,-1 ]
 }}
}}""")

def save(name):
    (out / name).write_text("#VRML V2.0 utf8\n" + "\n".join(shapes), encoding="ascii")
    shapes.clear()

box(".03 .19 .16",0,0,.1,20.95,17.78,1.2)
for sign in (-1,1):
    for i in range(-3,4):
        box(gold,i*2.54,sign*8.15,0,1.45,1.55,1.35)
box(metal,-3,0,1.3,11,11,1.65)
box(metal,8.35,0,1.3,7.4,9,3.2)
box(black,12.05,0,1.65,.05,8.1,2.5)
box(".28 .3 .31",12.09,0,2.65,.06,6,.5)
box(metal,5,5.65,1.3,3,2,1)
box(black,5,5.65,2.3,1.6,1.4,.45)
for i in range(3):
    box(gold,4+i*1.6,-5.7,1.3,1,.65,.45)
save("xiao.wrl")

box(black,-17.5,0,0,2.54,10.16,11.8)
box(".05 .16 .24",0,0,11.8,38,11.9,1.2)
box(black,2,0,13,30,11,1.4)
box(".04 .13 .17",2,0,14.4,23,5.75,.05)
for i in range(4):
    box(metal,-17.5,3.81-i*2.54,-2,1,1,15.4)
save("oled.wrl")

box(white,0,1.75,.15,7.95,5,1.4)
for s in (-1,1):
    box(white,s*3.55,1.75,1.55,.85,5,5)
    box(white,0,1.75+s*2.2,1.55,6.3,.6,5)
    box(metal,s,1.35,1.55,.5,.5,4)
    box(metal,s,-1.9,0,.6,3.8,.25)
    box(metal,s*3.4,1.75,0,1.2,3,.2)
save("jst.wrl")

source = (here / "pepper/pepper.kicad_pcb").read_text(encoding="utf8")
board = source.replace("KICAD9_3DMODEL_DIR","KICAD10_3DMODEL_DIR")
for f in reversed(children(parse(board),"footprint")):
    ref = prop(f,"Reference")[2]
    models = switches if ref.startswith("SW") else {"J1":["oled.wrl"],"J2":["jst.wrl"],"U1":["xiao.wrl"]}.get(ref)
    if ref in ("R1","R2"):
        attr = child(f,"attr")
        assert attr[1:] == ["smd","dnp"]
        board = board[:attr.start] + "(attr smd)" + board[attr.end:]
    if models:
        block = board[f.start:f.end-1]
        for m in reversed(children(f,"model")):
            block = block[:m.start-f.start] + block[m.end-f.start:]
        for name in models:
            block += '\n(model "${KIPRJMOD}/' + name + '" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))'
        board = board[:f.start] + block + board[f.end-1:]
assert len(children(parse(board),"footprint")) == 48
(out / "preview-only.kicad_pcb").write_text(board, encoding="utf8")
