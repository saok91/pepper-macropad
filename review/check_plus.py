"""Check Seeed's actual module PCB against the carrier, using numpy and shapely."""
from pathlib import Path
import sys, zipfile, hashlib, json
import numpy as np
from shapely.geometry import Point,Polygon,LineString,box
from sexpr import parse, children,child,prop
root=Path(__file__).resolve().parents[1]
src=Path(sys.argv[1]) if len(sys.argv)>1 else root/'case/.layers/plus.zip'
with zipfile.ZipFile(src) as z:
    data=z.read(next(n for n in z.namelist() if n.endswith('v1.1.kicad_pcb')))
digest=hashlib.sha256(data).hexdigest()
assert digest=='5a27d0975005abeab356ee8355f3df62d75c01b4f50fe582eaa6448aec16d870'
module=parse(data.decode())
pcb=parse((root/'kicad/pepper/pepper.kicad_pcb').read_text(encoding='utf8'))
def fps(r):return {prop(f,'Reference')[2]:f for f in children(r,'footprint')}
def xy(n,key='at'):return np.array(child(n,key)[1:3],float)
def pads(f):return children(f,'pad')
def poly(g):return Polygon([list(map(float,p[1:])) for p in children(child(g,'pts'),'xy')])
def net(p):return child(p,'net')[-1].lstrip('/')
m=fps(module)
u=fps(pcb)['U1']
assert child(u,'layer')[1]=='B.Cu' and child(u,'at')[3]=='90'
dest={int(p[1]):p for p in pads(u)}
def target(i):return xy(u)+xy(dest[i])[::-1]*[1,-1]
def project(p):return xy(u)-(p-xy(m['U4']))[::-1]
results={}
signals=['R5','R4','R3','R2','SDA','SCL','R1','C4','C3','C2','C1','+3V3','GND']
for i in range(1,24):
    pp=[p for p in pads(m['U4']) if int(p[1])==i]
    ref=net(pp[0])
    name=child(dest[i],'pinfunction')[1]
    expected={12:'3V3',13:'GND_POWER',14:'VBUS'}.get(i,name)
    assert ref.replace('{slash}','/')==expected,(i,ref,expected)
    assert net(dest[i])==signals[i-1] if i<=13 else net(dest[i]).startswith('unconnected-')
    # Primary pins have an inner annular ring plus the castellated contact.
    pts=[project(xy(m['U4'])+xy(p)) for p in pp]
    assert all(abs(q[1]-target(i)[1])<1e-6 for q in pts)
    delta=target(i)-np.mean(pts,axis=0)
    assert np.linalg.norm(delta)<(.00001 if i<=14 else .236)
    results[i]=[ref,net(dest[i]),delta.round(6).tolist()]
for i,ref,sig in [(24,'TP5','SWDIO'),(25,'TP3','SWDCLK'),(26,'TP2','RESET'),(27,'TP1','GND_POWER'),(32,'BAT0','VBAT'),(33,'GND0','GND_POWER')]:
    p=pads(m[ref])[0]
    assert net(p)==sig
    delta=target(i)-project(xy(m[ref]))
    assert np.linalg.norm(delta)<(.000001 if i>=32 else .008)
    assert np.all(abs(delta)+xy(p,'size')[::-1]/2 < xy(dest[i],'size')[::-1]/2)
    if i>=27:assert net(dest[i])==('BAT' if i==32 else 'GND')
    else:assert net(dest[i]).startswith('unconnected-')
    results[i]=[sig,net(dest[i]),delta.round(6).tolist()]
assert set(results)==set(dest)
zone=next(z for z in children(pcb,'zone') if children(z,'keepout'))
assert set(child(zone,'layers')[1:])=={'F.Cu','B.Cu'}
for k in ('pads','vias','tracks','copperpour'):assert child(child(zone,'keepout'),k)[1]=='not_allowed'
clear=poly(child(zone,'polygon'))
ant=project(xy(m['ANT1']))
assert child(m['ANT1'],'at')[3]=='180'
antenna=box(*(ant-[1.6,.8]),*(ant+[1.6,.8]))
for p in pads(m['ANT1']):
    center=project(xy(m['ANT1'])-xy(p))
    half=xy(p,'size')[::-1]/2
    antenna=antenna.union(box(*(center-half),*(center+half)))
rf=next(z for z in children(module,'zone') if child(z,'net_name')[1]=='Net-(ANT1-Pad3)')
antenna=antenna.union(Polygon([project(np.array(pt)) for pt in poly(child(rf,'polygon')).exterior.coords]))
assert clear.contains(antenna)
for z in children(pcb,'zone'):
    for g in children(z,'filled_polygon'):
        assert poly(g).buffer(0).intersection(clear).area<1e-7
for t in children(pcb,'segment'):
    assert LineString([xy(t,'start'),xy(t,'end')]).distance(clear)>=float(child(t,'width')[1])/2
for v in children(pcb,'via'):assert Point(xy(v)).distance(clear)>=float(child(v,'size')[1])/2
usb=project(xy(m['USB1']))
assert child(m['USB1'],'at')[3]=='180'
assert any(np.allclose(xy(l,'end'),[-7.35,4.5]) for l in children(m['USB1'],'fp_line'))
mouth=usb-[0,7.35]
assert mouth[1]<28.575
reset=project(xy(m['K1']))-28.575+5
case=json.loads((root/'case/print/checks.json').read_text())
for model in ('pepper-base','pepper-open'):
    opening=case[model]['usb']
    cx,cz=opening['centre_xz_mm']
    width,height=opening['size_mm']
    assert abs(cx-(mouth[0]-28.575+5))<.001
    assert width>=12 and height>=7 and 28.575-mouth[1]<1.25
assert np.allclose(reset,case['pepper-base']['reset']['inside_left_usb_mm'])
report=dict(seeed_pcb_sha256=digest,units='mm',pin_fields=['module','carrier','carrier_minus_module_xy'],pins=results,
    antenna_center=ant.round(6).tolist(),antenna_with_pads_and_pour=np.round(antenna.bounds,6).tolist(),
    copper_keepout=clear.bounds,minimum_keepout_margin=round(antenna.distance(clear.boundary),6),
    usb_mouth=mouth.round(6).tolist(),usb_overhang=round(28.575-mouth[1],6),reset_inside=reset.round(6).tolist())
(root/'review/final/plus.json').write_text(json.dumps(report,indent=2)+'\n')
print(len(results),report['antenna_with_pads_and_pour'],report['minimum_keepout_margin'],report['usb_mouth'])
