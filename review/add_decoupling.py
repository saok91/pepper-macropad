"""One-time additive change. Do not rerun after manual layout changes."""
from pathlib import Path
import uuid, shutil
import pcbnew
from sexpr import parse, child, children, prop
P=Path(__file__).resolve().parents[1]/'kicad/pepper'
S=P/'pepper.kicad_sch'; s=S.read_text(encoding='utf-8'); root=parse(s)
assert not any(prop(n,'Reference')[2]=='C1' for n in children(root,'symbol')), 'Already added'
backup=P.parents[1]/'review/pre-decoupling'; backup.mkdir(exist_ok=True)
for ext in ['sch','pcb','pro']: shutil.copy2(P/f'pepper.kicad_{ext}',backup)
libtext=Path('C:/Program Files/KiCad/10.0/share/kicad/symbols/Device.kicad_sym').read_text(encoding='utf-8')
c=next(n for n in children(parse(libtext),'symbol') if n[1]=='C')
embedded=libtext[c.start:c.end].replace('(symbol "C"','(symbol "Device:C"',1)
lib=child(root,'lib_symbols'); sheet=child(root,'uuid')[1]; ids={}
parts=[('C1','1uF','BAT',77,34),('C2','100nF','+3V3',64,46),('C3','4.7uF','+3V3',68,46)]
extra=''
for i,(ref,value,signal,_,__) in enumerate(parts):
    x=115.57+i*25.4; y=147.32; uid=str(uuid.uuid4()); ids[ref]=uid
    extra+=f'''\n(symbol (lib_id "Device:C") (at {x} {y} 0) (unit 1)
      (in_bom yes) (on_board yes) (dnp no) (uuid "{uid}")
      (property "Reference" "{ref}" (at {x+3} {y-1.27} 0) (effects (font (size 1.27 1.27))))
      (property "Value" "{value}" (at {x+3} {y+1.27} 0) (effects (font (size 1.27 1.27))))
      (property "Footprint" "Capacitor_SMD:C_0805_2012Metric" (at {x} {y} 0) (effects (font (size 1.27 1.27)) (hide yes)))
      (property "Datasheet" "" (at {x} {y} 0) (effects (font (size 1.27 1.27)) (hide yes)))
      (property "Description" "MLCC 0805, X5R/X7R, 10V minimum" (at {x} {y} 0) (effects (font (size 1.27 1.27)) (hide yes)))
      (pin "1" (uuid "{uuid.uuid4()}")) (pin "2" (uuid "{uuid.uuid4()}"))
      (instances (project "pepper" (path "/{sheet}" (reference "{ref}") (unit 1)))))
      (global_label "{signal}" (shape input) (at {x} {y-3.81} 0)
       (effects (font (size 1.27 1.27)) (justify left)) (uuid "{uuid.uuid4()}"))
      (global_label "GND" (shape input) (at {x} {y+3.81} 0)
       (effects (font (size 1.27 1.27)) (justify left)) (uuid "{uuid.uuid4()}"))
    '''
extra+=f'''\n(text "C1: local battery bypass. C2/C3: OLED 3V3 bypass.\\nUse protected 1S LiPo; capacitors do not provide battery protection."
 (at 108 163 0) (effects (font (size 1.27 1.27)) (justify left)) (uuid "{uuid.uuid4()}"))\n'''
s=s[:root.end-1]+extra+s[root.end-1:]; s=s[:lib.end-1]+embedded+s[lib.end-1:]
S.write_text(s,encoding='utf-8')
b=pcbnew.LoadBoard(str(P/'pepper.kicad_pcb'))
def pt(x,y): return pcbnew.VECTOR2I(pcbnew.FromMM(x),pcbnew.FromMM(y))
net={n.GetNetname():n for n in b.GetNetInfo().NetsByNetcode().values()}; padpos={}
for ref,value,signal,x,y in parts:
    f=pcbnew.FootprintLoad('C:/Program Files/KiCad/10.0/share/kicad/footprints/Capacitor_SMD.pretty','C_0805_2012Metric')
    b.Add(f); f.SetReference(ref); f.SetValue(value); f.SetFPID(pcbnew.LIB_ID('Capacitor_SMD','C_0805_2012Metric'))
    f.SetPosition(pt(x,y)); f.Flip(f.GetPosition(),pcbnew.FLIP_DIRECTION_TOP_BOTTOM)
    f.GetField('Datasheet').SetText(''); f.GetField('Description').SetText('MLCC 0805, X5R/X7R, 10V minimum')
    path=pcbnew.KIID_PATH(); path.push_back(pcbnew.KIID(sheet)); path.push_back(pcbnew.KIID(ids[ref])); f.SetPath(path)
    for pad in f.Pads():
        pad.SetNet(net[signal if pad.GetNumber()=='1' else 'GND'])
        padpos[(ref,pad.GetNumber())]=tuple(pcbnew.ToMM(pad.GetPosition()))
def route(name,points):
    for a,c in zip(points,points[1:]):
        t=pcbnew.PCB_TRACK(b); t.SetStart(pt(*a)); t.SetEnd(pt(*c)); t.SetLayer(pcbnew.B_Cu)
        t.SetWidth(pcbnew.FromMM(.25)); t.SetNet(net[name]); b.Add(t)
route('BAT',[(74.75,34),padpos[('C1','1')]])
route('+3V3',[padpos[('C2','1')],(63.05,47.5),(67.05,47.5),padpos[('C3','1')]])
route('+3V3',[(70,43.5),(70,44.5),(67.0875,44.5),padpos[('C3','1')]])
# Final refinement: avoid a starved thermal at C2, with a direct ground via.
for f in b.GetFootprints():
    if f.GetReference()=='C2':
        for pad in f.Pads():
            if pad.GetNumber()=='2': pad.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
ground=pcbnew.PCB_TRACK(b); ground.SetStart(pt(*padpos[('C2','2')])); ground.SetEnd(pt(64.95,44.9))
ground.SetLayer(pcbnew.B_Cu); ground.SetWidth(pcbnew.FromMM(.3)); ground.SetNet(net['GND']); b.Add(ground)
via=pcbnew.PCB_VIA(b); via.SetPosition(pt(64.95,44.9)); via.SetWidth(pcbnew.FromMM(.6)); via.SetDrill(pcbnew.FromMM(.3))
via.SetViaType(pcbnew.VIATYPE_THROUGH); via.SetLayerPair(pcbnew.F_Cu,pcbnew.B_Cu); via.SetNet(net['GND']); b.Add(via)
pcbnew.SaveBoard(str(P/'pepper.kicad_pcb'),b)
print(padpos)
