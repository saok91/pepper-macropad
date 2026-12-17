import pcbnew as k
from pathlib import Path
import sys
sys.path.insert(0,'review')
from sexpr import *
d=Path('kicad/pepper')
pcb=d/'pepper.kicad_pcb'
sch=d/'pepper.kicad_sch'
lib=d/'pepper.pretty/XIAO-nRF52840-Plus-SMD.kicad_mod'
assert 'JST_XH' in pcb.read_text(encoding='utf8')
b=k.LoadBoard(str(pcb))
f=b.FindFootprintByReference('J2')
name='JST_PH_B2B-PH-SM4-TB_1x02-1MP_P2.00mm_Vertical'
value='B2B-PH-SM4-TB'
fp=k.FootprintLoad('C:/Program Files/KiCad/10.0/share/kicad/footprints/Connector_JST.pretty',name)
def pt(x,y):return k.VECTOR2I(round(x*1e6),round(y*1e6))
b.Add(fp)
fp.SetFPID(k.LIB_ID('Connector_JST',name))
fp.SetReference('J2');fp.SetValue(value);fp.SetPath(f.GetPath())
fp.SetPosition(pt(85,39.5));fp.Flip(fp.GetPosition(),k.FLIP_DIRECTION_TOP_BOTTOM)
for p in fp.Pads():
 print(p.GetNumber(),k.ToMM(p.GetPosition()))
 if p.GetNumber() in ['1','2']:
  old=f.FindPadByNumber(p.GetNumber())
  p.SetNet(old.GetNet());p.SetPinFunction(old.GetPinFunction());p.SetPinType(old.GetPinType())
b.Remove(f)
u=b.FindFootprintByReference('U1')
for n,x in [('32',45.110445),('33',43.110445)]:
 u.FindPadByNumber(n).SetPosition(pt(x,45.03698))
for t in b.GetTracks():
 if t.GetNetname()!='BAT':continue
 if t.GetStart()==pt(45.102113,45.521823):
  t.SetStart(pt(45.110445,45.03698));t.SetEnd(pt(45.110445,43.889555))
 elif t.GetStart()==pt(45.102113,43.897887):t.SetStart(pt(45.110445,43.889555))
s=sch.read_text(encoding='utf8')
j=next(n for n in children(parse(s),'symbol') if prop(n,'Reference')[2]=='J2')
s=s[:j.start]+s[j.start:j.end].replace(prop(j,'Footprint')[2],'Connector_JST:'+name).replace('"Value" "Conn_01x02"','"Value" "'+value+'"')+s[j.end:]
k.ZONE_FILLER(b).Fill(b.Zones())
k.SaveBoard(str(pcb),b)
lib.write_text(lib.read_text().replace('-5.517823 -0.993988','-5.03298 -1.00232').replace('-5.517823 1.006012','-5.03298 0.99768'))
sch.write_text(s,encoding='utf8')
