"""Pepper FDM enclosure. Python 3, Shapely >= 2.1, numpy. Dimensions in mm."""
from pathlib import Path
from collections import Counter
import hashlib, json, struct, sys
import numpy as np
import shapely as s
from shapely.geometry import box, Point, Polygon

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root/'review'))
from sexpr import parse, children, child, prop

out = root/'case/print'
out.mkdir(exist_ok=True)
pcb = root/'kicad/pepper/pepper.kicad_pcb'
spec = json.loads((root/'plate/verification.json').read_text())
assert hashlib.sha256(pcb.read_bytes()).hexdigest() == spec['pcb_sha256'], 'Review PCB changes first'
W, H = spec['width_mm'], spec['height_mm']
parts = {prop(f,'Reference')[2]: f for f in children(parse(pcb.read_text(encoding='utf8')),'footprint')}

def pos(name):
    return tuple(round(float(c)-28.575,6) for c in child(parts[name],'at')[1:3])

gap = 0.30   # radial skirt play
pilot = 1.7  # try on coupon with actual plastic screw
report = {}

def rounded(x,y,w,h,r):
    return box(x+r,y+r,x+w-r,y+h-r).buffer(r,quad_segs=12)

def post(x,y):
    return Point(x,y).buffer(2.2) - Point(x,y).buffer(pilot/2)

def export(name, layers, face_down=False):
    """Stack constant sections. Triangulate exposed faces only, checking the serialized mesh."""
    faces = []
    prev, low = Polygon(), 0
    expected = 0
    for high, section in layers + [(layers[-1][0],Polygon())]:
        assert section.is_valid
        expected += (high-low)*section.area
        for surface, up in [(prev-section,True),(section-prev,False)]:
            for t in s.constrained_delaunay_triangles(surface).geoms:
                tri = [(x,y,low) for x,y in list(t.exterior.coords)[:3]]
                faces.append(tri if t.exterior.is_ccw == up else tri[::-1])
        for poly in s.get_parts(s.orient_polygons(section)):
            for ring in [poly.exterior,*poly.interiors]:
                for a,b in zip(ring.coords, list(ring.coords)[1:]):
                    faces.extend([[(*a,low),(*b,low),(*b,high)],[(*a,low),(*b,high),(*a,high)]])
        low,prev = high,section
    # Split long edges where the USB notch meets an otherwise continuous wall.
    vertices = {p for tri in faces for p in tri}
    complete = []
    while faces:
        tri = faces.pop()
        for i in range(3):
            a,b,c = tri[i:]+tri[:i]
            if a[2]!=b[2] or (a[0]!=b[0] and a[1]!=b[1]): continue
            k = 0 if a[0]==b[0] else 1
            mid = next((p for p in vertices if p[2]==a[2] and p[k]==a[k]
                        and min(a,b)<p<max(a,b)),None)
            if mid:
                faces.extend([[a,mid,c],[mid,b,c]])
                break
        else:
            complete.append(tri)
    v = np.array(complete,dtype='<f4')
    if not face_down:  # KiCad +Y down. Bezels are inverted on the bed.
        v[:,:,1] *= -1
        v = v[:,::-1,:]
    v -= v.min(axis=(0,1))
    a,b,c = v.transpose(1,0,2).astype(float)
    n = np.cross(b-a,c-a)
    norm = np.linalg.norm(n,axis=1)
    assert norm.min()>1e-7
    data = bytearray(bytes(80)+struct.pack('<I',len(v)))
    for normal, tri in zip(n/norm[:,None],v):
        data.extend(struct.pack('<12fH',*normal,*tri.flatten(),0))
    edges = Counter()
    volume = 0
    for row in struct.iter_unpack('<12fH',data[84:]):
        p,q,r = row[3:6],row[6:9],row[9:12]
        edges.update([(p,q),(q,r),(r,p)])
        volume += np.dot(p,np.cross(q,r))/6
    bad = [e for e,count in edges.items() if count!=1 or edges[e[::-1]]!=1]
    assert not bad,(name,bad[:4])
    assert abs(volume-expected)<0.1,(volume,expected)
    (out/(name+'.stl')).write_bytes(data)
    report[name] = dict(size_mm=v.max(axis=(0,1)).astype(float).round(3).tolist(),
                        triangles=len(v),volume_mm3=round(volume,2),unpaired_edges=len(bad))

def shells(w,h):
    return [rounded(-d,-d,w+2*d,h+2*d,d+0.3) for d in (0.65,2.85,2.85+gap,5)]

inside, neck, sleeve, outer = shells(W,H)
posts = s.union_all([post(*pos(ref)) for ref in spec['mounts']])
for ref,f in parts.items():
    if ref.startswith('H'): continue
    x,y = pos(ref)
    for pad in children(f,'pad'):
        # Bounding circles include all pad rotations.
        dx,dy = map(float,child(pad,'at')[1:3])
        at = child(f,'at')
        angle = -np.radians(float(at[3]) if len(at)>3 else 0)
        p = Point(x+dx*np.cos(angle)-dy*np.sin(angle),y+dx*np.sin(angle)+dy*np.cos(angle))
        assert posts.distance(p) > np.hypot(*map(float,child(pad,'size')[1:3]))/2,ref

ux,uy = pos('U1')
usb = box(ux-10,-8,ux+10,0)
# Seeed Plus v1.1, K1 relative to U4. B.Cu mirror followed by 90°.
assert child(parts['U1'],'layer')[1]=='B.Cu' and child(parts['U1'],'at')[3]=='90'
rx,ry = round(ux-(99.2886-105.01),6),round(uy-(157.0736-148.49788),6)
service = Point(rx,ry).buffer(1.5,quad_segs=48)
assert inside.contains(service) and posts.disjoint(service)
bay = rounded(20,50,36,37,2)
rails = (bay.buffer(1.6)-bay)-box(39,46,59,58)
assert rails.disjoint(posts)
wall = outer-inside
# RBC-14309 along the right side. Keep the 12 mm lead envelope clear.
sx,sy = W+0.65,38
body_length,travel_window = 19,10
half = body_length/2+0.4
window = box(sx-1,sy-travel_window/2,sx+6,sy+travel_window/2)
recess = box(sx+1.4,sy-8,sx+6,sy+8)
ledge = box(sx-6,sy-half-1.6,sx+1,sy+half+1.6)
stops = ledge-box(sx-7,sy-half,sx+2,sy+half)
clearance = box(sx-15,sy-half,sx,sy+half)
assert clearance.disjoint(rails|posts) and ledge.disjoint(rails|posts)

def switched(z,section):
    if z<=5: section |= ledge
    elif z<=10.4: section |= stops
    if 4<z<=11: section -= recess
    if 5.3<z<=9.7: section -= window
    return z,section

steps = [2.4,4,5,5.3,6.4,9,9.7,10.4,11,18,22.6,26.6]
def base(z):
    if z<=2.4: return outer-service
    section = wall if z<=22.6 else neck-inside
    if z<=6.4: section |= rails
    if z<=18: section |= posts
    if z>9: section -= usb
    return section
export('pepper-base',[switched(z,base(z)) for z in steps])
sample = box(sx-9,sy-14,W+5,sy+14)
export('test-switch',[switched(z,base(z)&sample) for z in steps[:9]+[13]])

keys = rounded(-0.9,21.6,W+1.8,H-21.6+0.9,1.3)
ox,oy = pos('J1')
oled = rounded(ox-20.5,oy-7.5,41,15,1)
for i in range(1,18):
    x,y = pos('SW'+str(i))
    w,h = (19,9.5) if i==15 else (9.5,19) if i in (11,17) else (9.5,9.5)
    assert keys.contains(box(x-w,y-h,x+w,y+h))
export('pepper-bezel',[(2,outer-keys-oled),(6,outer-sleeve-usb)],True)

# Small matching pair has the same wall, shoulder, corner and pilot as the full case.
i,n,l,o = shells(23,14)
export('test-base',[(2.4,o),(6.4,(o-i)|post(11,7)),(10.4,(n-i)|post(11,7))])
export('test-bezel',[(2,o-i),(6,o-l)],True)
# Check the actual binary STL, including both rims and the closed former window.
raw=(out/'pepper-base.stl').read_bytes()
mesh=np.ndarray((len(raw[84:])//50,3,3),'<f4',raw,96,(50,12,4)).astype(float)
for z in [0,2.4]:
    flat=mesh[np.isclose(mesh[:,:,2],z).all(axis=1),:,:2]
    surface=s.union_all(s.polygons(flat))
    surface=next(g for g in s.get_parts(surface) if g.exterior.distance(Point(rx+5,H+5-ry))>2 and Polygon(g.exterior).contains(Point(rx+5,H+5-ry)))
    rim=np.array(next(r for r in surface.interiors if Polygon(r).contains(Point(rx+5,H+5-ry))).coords)
    radii=np.linalg.norm(rim-[rx+5,H+5-ry],axis=1)
    assert len(rim)==193 and np.max(abs(radii-1.5))<.00002
report['pepper-base']['reset']={'diameter_mm':3,'inside_left_usb_mm':[rx+5,ry+5],
                                'stl_xy_mm':[rx+5,H+5-ry],'floor_mm':2.4}
(out/'checks.json').write_text(json.dumps(report,indent=2)+'\n')
print(report)
