"""One-time addition of optional 0805 OLED pull-ups to the reviewed design."""
from pathlib import Path
import uuid, shutil
import pcbnew
from sexpr import parse, child, children, prop
P=Path(__file__).resolve().parents[1]/'kicad/pepper'
S=P/'pepper.kicad_sch'; s=S.read_text(encoding='utf-8'); root=parse(s)
assert not any(prop(n,'Reference')[2] in ['R1','R2'] for n in children(root,'symbol')), 'Already added'
backup=P.parents[1]/'review/pre-pullups'; backup.mkdir(exist_ok=True)
for ext in ['sch','pcb','pro']: shutil.copy2(P/f'pepper.kicad_{ext}',backup)
libtext=Path('C:/Program Files/KiCad/10.0/share/kicad/symbols/Device.kicad_sym').read_text(encoding='utf-8')
r=next(n for n in children(parse(libtext),'symbol') if n[1]=='R')
embedded=libtext[r.start:r.end].replace('(symbol "R"','(symbol "Device:R"',1)
lib=child(root,'lib_symbols'); sheet=child(root,'uuid')[1]; ids={}
extra=''
for ref,x,signal in [('R1',120.65,'SDA'),('R2',146.05,'SCL')]:
    uid=str(uuid.uuid4()); ids[ref]=uid
    extra+=f'''\n(symbol (lib_id "Device:R") (at {x} 114.3 0) (unit 1)
      (in_bom yes) (on_board yes) (dnp yes) (uuid "{uid}")
      (property "Reference" "{ref}" (at {x+3} 113.73 0) (effects (font (size 1.27 1.27))))
      (property "Value" "4.7k" (at {x+3} 116.27 0) (effects (font (size 1.27 1.27))))
      (property "Footprint" "Resistor_SMD:R_0805_2012Metric" (at {x} 115 0) (effects (font (size 1.27 1.27)) (hide yes)))
      (property "Datasheet" "" (at {x} 115 0) (effects (font (size 1.27 1.27)) (hide yes)))
      (property "Description" "Optional I2C pull-up; fit if OLED has no suitable pull-ups" (at {x} 115 0) (effects (font (size 1.27 1.27)) (hide yes)))
      (pin "1" (uuid "{uuid.uuid4()}")) (pin "2" (uuid "{uuid.uuid4()}"))
      (instances (project "pepper" (path "/{sheet}" (reference "{ref}") (unit 1)))))
      (global_label "{signal}" (shape input) (at {x} 110.49 0)
       (effects (font (size 1.27 1.27)) (justify left)) (uuid "{uuid.uuid4()}"))
      (global_label "+3V3" (shape input) (at {x} 118.11 0)
       (effects (font (size 1.27 1.27)) (justify left)) (uuid "{uuid.uuid4()}"))
    '''
extra+=f'''\n(text "R1/R2: optional 4.7k I2C pull-ups to 3V3.\\nDNP when suitable pull-ups are fitted on OLED module."
 (at 115 128 0) (effects (font (size 1.27 1.27)) (justify left)) (uuid "{uuid.uuid4()}"))\n'''
s=s[:root.end-1]+extra+s[root.end-1:]
s=s[:lib.end-1]+embedded+s[lib.end-1:]
S.write_text(s,encoding='utf-8')
b=pcbnew.LoadBoard(str(P/'pepper.kicad_pcb'))
def pt(x,y): return pcbnew.VECTOR2I(pcbnew.FromMM(x),pcbnew.FromMM(y))
net={n.GetNetname():n for n in b.GetNetInfo().NetsByNetcode().values()}
padpos={}
for ref,y,signal in [('R1',34.5,'SDA'),('R2',38.73,'SCL')]:
    f=pcbnew.FootprintLoad('C:/Program Files/KiCad/10.0/share/kicad/footprints/Resistor_SMD.pretty','R_0805_2012Metric')
    b.Add(f)
    f.SetReference(ref); f.SetValue('4.7k'); f.SetFPID(pcbnew.LIB_ID('Resistor_SMD','R_0805_2012Metric'))
    f.SetPosition(pt(67,y)); f.Flip(f.GetPosition(),pcbnew.FLIP_DIRECTION_TOP_BOTTOM)
    f.SetAttributes(f.GetAttributes()|pcbnew.FP_DNP)
    f.GetField('Datasheet').SetText('')
    f.GetField('Description').SetText('Optional I2C pull-up; fit if OLED has no suitable pull-ups')
    path=pcbnew.KIID_PATH()
    path.push_back(pcbnew.KIID(sheet)); path.push_back(pcbnew.KIID(ids[ref]))
    f.SetPath(path)
    for pad in f.Pads():
        pad.SetNet(net[signal if pad.GetNumber()=='1' else '+3V3'])
        padpos[(ref,pad.GetNumber())]=tuple(pcbnew.ToMM(pad.GetPosition()))
def route(name,points):
    for a,c in zip(points,points[1:]):
        t=pcbnew.PCB_TRACK(b); t.SetStart(pt(*a)); t.SetEnd(pt(*c)); t.SetLayer(pcbnew.B_Cu)
        t.SetWidth(pcbnew.FromMM(.2)); t.SetNet(net[name]); b.Add(t)
print('PAD POSITIONS',padpos)
route('SDA',[(61,36.19),(63,34.19),(65.74,34.19),padpos[('R1','1')]])
route('SCL',[(61,38.73),padpos[('R2','1')]])
route('+3V3',[padpos[('R1','2')],(70,36.55),(70,38.73),(70,43.5),(63.23,43.5),(61,41.27)])
route('+3V3',[padpos[('R2','2')],(70,38.73)])
pcbnew.SaveBoard(str(P/'pepper.kicad_pcb'),b)
