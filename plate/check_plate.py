"""Read delivered ASCII DXF independently of generator; check closed 1:1 cut paths."""
from pathlib import Path
import json, hashlib, sys
from shapely.geometry import Polygon, Point, box
from shapely.ops import unary_union
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'review'))
from sexpr import parse, children, child, prop

P = Path(__file__).resolve().parent
def read_dxf(path):
    lines = path.read_text().splitlines()
    assert len(lines) % 2 == 0
    pairs = [(int(lines[i]), lines[i+1]) for i in range(0, len(lines), 2)]
    i = pairs.index((9, '$INSUNITS'))
    assert pairs[i+1] == (70, '4'), 'DXF units must be mm'
    polys, circles = [], []
    for i, pair in enumerate(pairs):
        if pair not in ((0, 'LWPOLYLINE'), (0, 'CIRCLE')):
            continue
        end = next(j for j in range(i+1, len(pairs)) if pairs[j][0] == 0)
        body = pairs[i+1:end]
        fields = dict(body)
        if pair[1] == 'CIRCLE':
            circles.append((float(fields[10]), float(fields[20]), float(fields[40])))
        else:
            assert int(fields[70]) & 1, 'Open cut path'
            xs = [float(v) for c,v in body if c == 10]
            ys = [float(v) for c,v in body if c == 20]
            assert len(xs) == len(ys) == int(fields[90])
            g = Polygon(zip(xs, ys))
            assert g.is_valid and g.area > 0
            polys.append(g)
    outline, cuts = polys[0], polys[1:]
    cuts += [Point(x,y).buffer(r, quad_segs=64) for x,y,r in circles]
    for i,g in enumerate(cuts):
        assert outline.contains(g)
        assert all(g.disjoint(other) for other in cuts[i+1:])
    material = outline.difference(unary_union(cuts))
    assert material.geom_type == 'Polygon' and material.is_valid
    return outline, polys, circles, material

outline, polys, circles, material = read_dxf(P/'pepper-plate-1.5mm.dxf')
assert len(polys) == 19 and len(circles) == 5
assert outline.bounds == (0.0, 0.0, 76.2, 118.109625)
full_outline, full_polys, full_circles, full_material = read_dxf(P/'pepper-plate-full-1.5mm.dxf')
assert full_outline.equals(box(*outline.bounds))
assert full_polys[1:] == polys[1:] and full_circles == circles
assert full_material.difference(material).equals(box(0,94.684625,25.925,118.109625))
assert material.within(full_material)
root = parse((P.parent/'kicad/pepper/pepper.kicad_pcb').read_text(encoding='utf-8'))
fps = {prop(f,'Reference')[2]: f for f in children(root,'footprint')}
for i in range(1,18):
    at = child(fps[f'SW{i}'], 'at')
    x, y = float(at[1])-28.575, 118.109625-(float(at[2])-28.575)
    assert not material.intersects(Point(x,y))
    # 14 mm opening with material immediately beyond both locking-clip edges.
    vertical=i in (11,17)
    assert (float(at[3]) if len(at)>3 else 0)==(90 if vertical else 0)
    for sign in (-1,1):
        def edge(d):
            return Point(x+sign*d,y) if vertical else Point(x,y+sign*d)
        assert not material.intersects(edge(6.99))
        assert material.contains(edge(7.01))
        if i in (11,15,17):
            assert polys[i].contains(Point(x,y+sign*11.9) if vertical else Point(x+sign*11.9,y))
for i,(x,y,r) in zip(range(2,7), circles):
    at = child(fps[f'H{i}'], 'at')
    assert abs(x-(float(at[1])-28.575)) < 1e-6
    assert abs(y-(118.109625-float(at[2])+28.575)) < 1e-6 and r == 1.1
coupon, cp, ch, cm = read_dxf(P/'fit-coupon-1.5mm.dxf')
assert coupon.bounds == (0.,0.,66.,50.) and len(cp) == 4 and not ch
from shapely.affinity import translate, rotate
for i in (11,17):
    a,b=map(float,child(fps[f'SW{i}'],'at')[1:3])
    centred=translate(polys[i],28.575-a,b-28.575-118.109625)
    assert centred.equals_exact(translate(cp[3],-54,-28),1e-6)
    assert centred.equals_exact(rotate(translate(cp[2],-24,-13),90,origin=(0,0)),1e-6)
result = {'status':'PASS', 'tests':['DXF mm units','closed valid contours','no overlaps',
          '17 switch centres and locking clips','5 mounting hole centres','coupon geometry'],
          'vertical_2u':'SW11/SW17 joined, rotated 90 degrees, coupon matches',
          'full_dxf_sha256':hashlib.sha256((P/'pepper-plate-full-1.5mm.dxf').read_bytes()).hexdigest(),
          'dxf_sha256':hashlib.sha256((P/'pepper-plate-1.5mm.dxf').read_bytes()).hexdigest(),
          'physical_fit_tested':False}
(P/'dxf-check.json').write_text(json.dumps(result, indent=2)+'\n')
print(json.dumps(result, indent=2))
