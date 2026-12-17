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
pilot = 3.2  # ruthex RX-M2x4, target finished bore
depth, radius = 5.6, 3.3
post_z, shoulder = 13, 22.6
x_offset = 5
report = {}

def rounded(x,y,w,h,r):
    return box(x+r,y+r,x+w-r,y+h-r).buffer(r,quad_segs=12)

def circles(points,r):
    return s.union_all([Point(p).buffer(r) for p in points])

# Opposed detents halfway along the free runs of the two long PETG walls.
# Heights below are in print coordinates (bezel face down). A plain skirt
# also fits the same grooved base if this printer cannot resolve the ramps.
ramp = [(3.4,0),(3.6,.18),(3.8,.36),(4,.54),(4.2,.54),(4.4,.36),(4.6,.18),(6,0)]
stations = [42,H-26]

def sides(w,ys,half,inner,outer):
    return s.union_all([box(a,y-half,b,y+half) for y in ys
                        for a,b in [(-outer,-inner),(w+inner,w+outer)]])

def collar(w,ys,ring,z0):
    relief = sides(w,ys,3.5,2.35,3.0)
    return [(z0+1.2,ring),(z0+2.8,ring-relief),(z0+4,ring)]

def skirt(w,ys,ring,lip):
    result = []
    for z,projection in ramp:
        section = ring
        if projection:
            section |= sides(w,ys,3,2.85+gap-projection,3.45)
        result.append((z,section))
    # Compare each intersecting pair of solid layers in assembly coordinates.
    for (a,_),(b,wall) in zip([(2,None)]+result,result):
        for (u,_),(v,neck_section) in zip([(0,None)]+lip,lip):
            if min(6-a,v)-max(6-b,u)>1e-6:
                assert wall.disjoint(neck_section)
    return result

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
    # Split long edges where openings meet an otherwise continuous wall.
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
mounts = [pos(ref) for ref in spec['mounts']]
posts = circles(mounts,radius)
spacers = circles(mounts,2.2)
assert inside.contains(posts) and posts.area > 5*34
assert 0 < max(d for z,d in ramp)-gap < .5
assert radius-1.8 >= 1.3 and depth>=5
assert 3 < 16-(1.5+3.5+1.6+5) < depth
for ref,f in parts.items():
    if ref.startswith('H'): continue
    x,y = pos(ref)
    for pad in children(f,'pad'):
        # Bounding circles include all pad rotations.
        dx,dy = map(float,child(pad,'at')[1:3])
        at = child(f,'at')
        angle = -np.radians(float(at[3]) if len(at)>3 else 0)
        p = Point(x+dx*np.cos(angle)-dy*np.sin(angle),y+dx*np.sin(angle)+dy*np.cos(angle))
        # Thin insulating spacers reach the PCB. Wider brass seats end 5 mm below.
        assert spacers.distance(p) > np.hypot(*map(float,child(pad,'size')[1:3]))/2,ref

# With SW17 turned CCW, its local Y axis points right in the PCB top view.
sw17 = parts['SW17']
assert float(child(sw17,'at')[3]) == 90
left_limit = min(float(child(line,key)[2]) for line in children(sw17,'fp_line')
                 if child(line,'layer')[1]=='B.CrtYd' for key in ('start','end'))
h6_gap = pos('SW17')[0] + left_limit - pos('H6')[0] - 2.2
assert h6_gap > 0, 'H6 spacer overlaps SW17 socket courtyard'

ux,uy = pos('U1')
# Seeed Plus v1.1 USB1 footprint centreline, port faces -Y.
# Size for the cable overmould as the socket is recessed 4.44 mm.
port_x = round(ux+0.0064,6)
port_w, port_h, port_z = 13, 8, 14.8
bottom, roof = round(port_z-port_h/2,3), round(port_z+port_h/2,3)
usb = box(port_x-port_w/2,-6,port_x+port_w/2,0)
# The 9 mm shell projects 0.56 mm past the PCB. Relieve only the inside
# for vertical insertion, preserving 1.6 mm of the neck above the bridge.
entry = box(port_x-5.5,-1.25,port_x+5.5,0)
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

steps = sorted({2.4,4,5,5.3,6.4,9,9.7,10.4,11,post_z-depth,post_z,shoulder,bottom,roof})
def base(z):
    if z<=2.4: return outer-service
    section = wall
    if z<=6.4: section |= rails
    if z<=post_z:
        section |= posts
        if z>post_z-depth: section -= circles(mounts,pilot/2)
    if bottom<z<=roof: section -= usb
    if z>roof: section -= entry
    return section
lower = [switched(z,base(z)) for z in steps]
lip = collar(W,stations,neck-inside-entry,0)
export('pepper-base',lower+[(shoulder+z,section) for z,section in lip])
# Optional one-piece open rim, level with the top of the switch plate.
export('pepper-open',lower+[(24.6,wall-entry)])
sample_usb = box(port_x-12,-5,port_x+12,3)
export('test-usb',[(z,base(z)&sample_usb) for z in (2.4,bottom,roof,shoulder)])
sample = box(sx-9,sy-14,W+5,sy+14)
export('test-switch',[switched(z,base(z)&sample) for z in steps if z<=13])

keys = rounded(-0.9,21.6,W+1.8,H-21.6+0.9,1.3)
ox,oy = pos('J1')
oled = rounded(ox-20.5,oy-7.5,41,15,1)
for i in range(1,18):
    x,y = pos('SW'+str(i))
    w,h = (19,9.5) if i==15 else (9.5,19) if i in (11,17) else (9.5,9.5)
    assert keys.contains(box(x-w,y-h,x+w,y+h))
top = [(2,outer-keys-oled)]
ring = outer-sleeve
export('pepper-bezel',top+skirt(W,stations,ring,lip),True)
export('pepper-bezel-tape',top+[(6,ring)],True)
export('spacer-5mm',[(5,Point(0,0).buffer(2.2)-Point(0,0).buffer(1.2))])

# Open version: a non-metallic tile inside the existing plate notch.
# Print optical face down. Feet stick to the front of the PCB, not the XIAO.
plate_top, pcb_top = 24.6, 19.6
tile = rounded(0,0,25.625,23.125,.7)
feet = box(1,7,4,20) | box(22,4,25,20) | box(7,1,20,3.5)
assert tile.contains(feet) and feet.distance(Point(pos('H1'))) > 1.1
assert feet.disjoint(box(8.925,18.225,21.925,23.425))
export('corner-cover',[(1.6,tile),(4.8,feet)],True)
assert abs(pcb_top+4.8+.2-plate_top)<1e-6

# Vendor drawing: 1.2 mm PCB + 1.2 mm glass, excluding the 11.3 mm pin stack.
oled_thickness, oled_tape = 1.2+1.2, .4
oled_support = round(plate_top-pcb_top-oled_thickness-oled_tape,3)
assert oled_support>0
export('oled-foot',[(oled_support,box(0,0,3,3))])
sys.path.insert(0,str(root/'plate'))
from check_plate import material
plate_shape=s.affinity.affine_transform(material,[1,0,0,-1,0,H])
screen=box(ox-19,oy-6,ox+19,oy+6)
for i,pad in enumerate(children(parts['J1'],'pad')):
    x,y=map(float,child(pad,'at')[1:3])
    assert np.allclose([x,y],[1.5-19,2.19+i*2.54-6])
for piece in (screen,tile):
    assert piece.distance(plate_shape) >= .24999 and inside.contains(piece)
assert tile.disjoint(screen) and tile.bounds[3]<pos('SW1')[1]-7
report['open_top'] = dict(surface_mm=plate_top, pcb_surface_mm=pcb_top,
    corner_tape_mm=.2, oled_thickness_assumed_mm=oled_thickness,
    oled_tape_total_mm=oled_tape, oled_foot_mm=oled_support,
    min_plate_gap_mm=round(screen.distance(plate_shape),3), physical_fit_tested=False)

# One pair of clips, with a central heat-set test post.
i,n,l,o = shells(23,48)
boss=circles([(11,24)],radius)
test_lip=collar(23,[24],n-i,0)
export('test-base',[(2.4,o),(4.4,(o-i)|boss),
                    (10,((o-i)|boss)-circles([(11,24)],pilot/2))]+
                    [(10+z,section) for z,section in test_lip])
export('test-bezel',[(2,o-i)]+skirt(23,[24],o-l,test_lip),True)
# Check the actual binary STL, including both rims and the closed former window.
raw=(out/'pepper-base.stl').read_bytes()
mesh=np.ndarray((len(raw[84:])//50,3,3),'<f4',raw,96,(50,12,4)).astype(float)
for z in [0,2.4]:
    flat=mesh[np.isclose(mesh[:,:,2],z).all(axis=1),:,:2]
    surface=s.union_all(s.polygons(flat))
    centre=Point(rx+x_offset,H+5-ry)
    surface=next(g for g in s.get_parts(surface) if Polygon(g.exterior).contains(centre))
    rim=np.array(next(r for r in surface.interiors if Polygon(r).contains(centre)).coords)
    radii=np.linalg.norm(rim-centre.coords[0],axis=1)
    assert len(rim)==193 and np.max(abs(radii-1.5))<.00002
report['pepper-base']['reset']={'diameter_mm':3,'inside_left_usb_mm':[rx+5,ry+5],
                                'stl_xy_mm':[round(rx+x_offset,6),H+5-ry],'floor_mm':2.4}

# Verify the two rims and open span of every hole after STL orientation/rounding.
def check_bore(vertices,xy,r,lo,hi):
    d=np.linalg.norm(vertices[:,:2]-xy,axis=1)
    z=vertices[:,2]
    for level in (lo,hi):
        assert np.count_nonzero((abs(d-r)<2e-5)&(abs(z-level)<2e-5))==64,xy
    assert not np.any((d<r-2e-5)&(z>lo+2e-5)&(z<=hi+2e-5)),xy

base_vertices=np.unique(mesh.reshape(-1,3),axis=0)
for x,y in mounts:
    check_bore(base_vertices,(x+x_offset,H+5-y),pilot/2,post_z-depth,post_z)
# Check both rows of snap features in the actual oriented STLs.
raw=(out/'pepper-bezel.stl').read_bytes()
bv=np.ndarray(((len(raw)-84)//50,3,3),'<f4',raw,96,(50,12,4)).reshape(-1,3)
for y in stations:
    for side in (-1,1):
        edge=5 if side<0 else W+5
        for vertices,x,y0,z0 in [(bv,edge+side*(2.85+gap-.54),5+y-3,3.8),
                                 (base_vertices,edge+side*2.35,H+5-y-3.5,23.8)]:
            assert np.any(np.linalg.norm(vertices-[x,y0,z0],axis=1)<.00002)
report['hardware'] = dict(insert='RX-M2x4', bore_mm=pilot, depth_mm=depth,
    h6_spacer_to_sw17_courtyard_mm=round(h6_gap,4),
    pcb_mounts=spec['mounts'], pcb_screws='5 x M2x16', lower_spacer_mm=5,
    upper_spacer_mm=3.5, detents=4, snap_interference_mm=round(.54-gap,3),
    bezel_screws=0, stl_rim_checks=10, physical_fit_tested=False)

# Measure the closed opening directly on the outer face of each printed wall.
for name in ('pepper-base','pepper-open','test-usb'):
    raw=(out/(name+'.stl')).read_bytes()
    tris=np.ndarray(((len(raw)-84)//50,3,3),'<f4',raw,96,(50,12,4)).astype(float)
    front=tris[np.isclose(tris[:,:,1],tris[:,:,1].max()).all(axis=1)]
    panel=s.union_all(s.polygons(front[:,:,[0,2]]))
    assert panel.geom_type=='Polygon' and len(panel.interiors)==1
    cx=12 if name=='test-usb' else port_x+x_offset
    expected=box(cx-port_w/2,bottom,cx+port_w/2,roof)
    assert Polygon(panel.interiors[0]).symmetric_difference(expected).area < .001
    # Verify a straight cable path through the wall, including the bridge.
    lo,hi=tris.min(axis=1),tris.max(axis=1)
    assert not np.any((lo[:,0]<cx+port_w/2-.001)&(hi[:,0]>cx-port_w/2+.001)&
                      (lo[:,2]<roof-.001)&(hi[:,2]>bottom+.001)&
                      (hi[:,1]>tris[:,:,1].max()-5))
    report[name]['usb']=dict(size_mm=[port_w,port_h],centre_xz_mm=[cx,port_z],
                             cable_fit_tested=False)
(out/'checks.json').write_text(json.dumps(report,indent=2)+'\n')
print(report)
