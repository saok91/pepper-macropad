"""Generate millimetre 1:1 cut paths from current PCB; requires Python + Shapely.
Cherry nominal plate-mount cutout, NOT an arbitrary expanded rectangular hole.
DXF uses bottom-left origin, Y up. SVG uses top-left origin, Y down.
"""
from pathlib import Path
import sys, json, math, hashlib
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'review'))
from sexpr import parse, children, child, prop
from shapely.geometry import Polygon, Point, box
from shapely.ops import unary_union
from shapely import affinity
P=Path(__file__).resolve().parent; ROOT=P.parent
pcb=ROOT/'kicad/pepper/pepper.kicad_pcb'
r=parse(pcb.read_text(encoding='utf-8'))
fps={prop(f,'Reference')[2]: f for f in children(r,'footprint')}
X0,Y0=28.575,28.575; W,H=76.2,118.109625
def position(ref):
    at=child(fps[ref],'at'); return float(at[1])-X0,float(at[2])-Y0
def stab2u():
    pieces=[box(-7,-7,7,7)]
    for sign in [-1,1]:
        c=11.9*sign
        pieces.extend([box(c-3.325,-5.53,c+3.325,6.77),box(c-1.5,6.77,c+1.5,7.97)])
        pieces.append(box(7,-4.73,8.575,5.97) if sign>0 else box(-8.575,-4.73,-7,5.97))
        pieces.append(box(c+3.325,-2.3,c+4.2,.5) if sign>0 else box(c-4.2,-2.3,c-3.325,.5))
    return unary_union(pieces)
# Open notch removes metal above XIAO/antenna, including H1. Five supports remain.
outline=Polygon([(25.925,0),(W,0),(W,H),(0,H),(0,23.425),(25.925,23.425)])
cuts=[]; names=[]
for i in range(1,18):
    g=stab2u() if i in (11,15,17) else box(-7,-7,7,7)
    at=child(fps[f'SW{i}'],'at')
    angle=float(at[3]) if len(at)>3 else 0
    assert angle==(90 if i in (11,17) else 0)
    # PCB and SVG use downward Y, hence the negative sign.
    g=affinity.rotate(g,-angle,origin=(0,0))
    g=affinity.translate(g,*position(f'SW{i}'))
    cuts.extend(list(g.geoms) if g.geom_type=='MultiPolygon' else [g]); names.append(f'SW{i}')
# Full OLED module clearance, 0.75 mm at each horizontal end.
cuts.append(box(58.75-X0,33.75-Y0,98.25-X0,46.25-Y0)); names.append('OLED')
holes=[(*position(f'H{i}'),1.1) for i in range(2,7)]
allcuts=cuts+[Point(x,y).buffer(radius,quad_segs=64) for x,y,radius in holes]
assert outline.is_valid
for i,g in enumerate(allcuts):
    assert g.is_valid and outline.contains(g),(i,'outside outline')
    for other in allcuts[i+1:]: assert g.disjoint(other),'overlapping apertures'
plate=outline.difference(unary_union(allcuts)); assert plate.geom_type=='Polygon' and plate.is_valid
min_web=min([g.distance(outline.boundary) for g in allcuts]+[a.distance(b) for i,a in enumerate(allcuts) for b in allcuts[i+1:]])
assert min_web>=1.5,min_web
for i in range(1,18):
    x,y=position(f'SW{i}')
    dx,dy=(7.1,0) if i in (11,17) else (0,7.1)
    assert all(plate.contains(Point(x+s*dx,y+s*dy)) for s in (-1,1)),f'SW{i} clip support missing'
def write_dxf(path,outline,polys,circles,height):
    lines=[]
    def pair(code,value): lines.extend([str(code),str(value)])
    pair(0,'SECTION');pair(2,'HEADER');pair(9,'$ACADVER');pair(1,'AC1015');pair(9,'$INSUNITS');pair(70,4);pair(9,'$MEASUREMENT');pair(70,1);pair(0,'ENDSEC')
    pair(0,'SECTION');pair(2,'ENTITIES')
    for shape in [outline]+polys:
        coords=list(shape.exterior.coords)[:-1]
        pair(0,'LWPOLYLINE');pair(100,'AcDbEntity');pair(8,'CUT');pair(100,'AcDbPolyline');pair(90,len(coords));pair(70,1)
        for x,y in coords: pair(10,f'{x:.6f}');pair(20,f'{height-y:.6f}')
    for x,y,radius in circles:
        pair(0,'CIRCLE');pair(100,'AcDbEntity');pair(8,'CUT');pair(100,'AcDbCircle');pair(10,f'{x:.6f}');pair(20,f'{height-y:.6f}');pair(30,0);pair(40,radius)
    pair(0,'ENDSEC');pair(0,'EOF');path.write_text('\n'.join(lines)+'\n')
def pathdata(g):return 'M '+' L '.join(f'{x:.6f},{y:.6f}' for x,y in g.exterior.coords[:-1])+' Z'
def write_svg(path,outline,polys,circles,w,h,labels=None):
    a=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}mm" height="{h}mm" viewBox="0 0 {w} {h}">']
    a.append('<g fill="none" stroke="black" stroke-width="0.08">')
    for g in [outline]+polys:a.append(f'<path d="{pathdata(g)}"/>')
    for x,y,radius in circles:a.append(f'<circle cx="{x}" cy="{y}" r="{radius}"/>')
    a.append('</g>')
    if labels:
        a.append('<g fill="#256577" font-family="sans-serif" font-size="2" text-anchor="middle">')
        for name,(x,y) in labels:a.append(f'<text x="{x}" y="{y}">{name}</text>')
        a.append('</g>')
    a.append('</svg>');path.write_text('\n'.join(a))
write_dxf(P/'pepper-plate-1.5mm.dxf',outline,cuts,holes,H)
write_svg(P/'pepper-plate-1.5mm.svg',outline,cuts,holes,W,H)
# One-piece insulating plate replaces the separate corner cover. H1 stays unused.
full_outline=box(0,0,W,H)
write_dxf(P/'pepper-plate-full-1.5mm.dxf',full_outline,cuts,holes,H)
write_svg(P/'pepper-plate-full-1.5mm.svg',full_outline,cuts,holes,W,H)
write_svg(P/'preview-NOT-FOR-CUTTING.svg',outline,cuts,holes,W,H,[(f'SW{i}',position(f'SW{i}')) for i in range(1,18)])
# Cheap physical fit test: 1u switch + horizontal/vertical 2u assemblies, nominal geometry.
coupon_outline=box(0,0,66,50)
coupon=[affinity.translate(box(-7,-7,7,7),12,13),affinity.translate(stab2u(),24,37)]
coupon.append(affinity.translate(affinity.rotate(stab2u(),-90,origin=(0,0)),54,22))
assert all(coupon_outline.contains(g) for g in coupon)
assert all(a.disjoint(b) for i,a in enumerate(coupon) for b in coupon[i+1:])
write_dxf(P/'fit-coupon-1.5mm.dxf',coupon_outline,coupon,[],50)
write_svg(P/'fit-coupon-1.5mm.svg',coupon_outline,coupon,[],66,50)
result={'status':'GEOMETRY_PASS_PHYSICAL_FIT_REQUIRED','units':'mm','thickness_mm':1.5,'width_mm':W,'height_mm':H,'switch_count':17,'stabilizer_2u_keys':[11,15,17],'mounts':['H2','H3','H4','H5','H6'],'minimum_web_mm':round(min_web,4),'pcb_sha256':hashlib.sha256(pcb.read_bytes()).hexdigest(),'sources':['https://cdn.sparkfun.com/datasheets/Components/Switches/MX%20Series.pdf','https://www.xemstudio.com/objects/cherry-mx-plate-mount-stabilizer-cutouts/'],'note':'Cherry nominal geometry; clone stabilizer and cutter kerf require coupon fit. RF notch is conservative, not RF qualification.'}
(P/'verification.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
