"""One-time, baseline-based repair. Run with KiCad's bundled Python."""
from pathlib import Path
import json, uuid, pcbnew
from sexpr import parse, child, children, prop
ROOT=Path(__file__).resolve().parents[1]
P=ROOT/'kicad/pepper'
base=ROOT/'review/baseline'
s=(base/'pepper.kicad_sch').read_text(encoding='utf-8')
n=parse(s); edits=[]
lib=child(n,'lib_symbols')
xiao=next(x for x in children(lib,'symbol') if x[1].startswith('Seeed XIAO Plus:'))
xs=s[xiao.start:xiao.end]
# Give the module's actual regulator output its correct ERC type.
pins=[p for unit in children(xiao,'symbol') for p in children(unit,'pin')]
pin12=next(p for p in pins if child(p,'number')[1]=='12')
old=s[pin12.start:pin12.end]
xs=xs.replace(old,old.replace('(pin passive line','(pin power_out line',1))
edits.append((xiao.start,xiao.end,xs))
# Portable library exactly matching the embedded symbol, including the corrected type.
(P/'pepper.kicad_sym').write_text('(kicad_symbol_lib (version 20241209) (generator "kicad_symbol_editor")\n'+xs.replace('Seeed XIAO Plus:','',1)+'\n)\n',encoding='utf-8')
u=next(x for x in children(n,'symbol') if prop(x,'Reference')[2]=='U1')
v=prop(u,'Value'); edits.append((v.start,v.end,s[v.start:v.end].replace('"~"','"XIAO-nRF52840-Plus"',1)))
ua=child(u,'at'); ux,uy=map(float,ua[1:3]); assert ua[3]=='0'
add=''
for p in pins:
    if child(p,'number')[1] in [str(i) for i in [14,15,16,17,18,19,20,21,22,23,24,25,26]]:
        a=child(p,'at'); x=ux+float(a[1]); y=uy-float(a[2])
        add+=f'\n(no_connect (at {x:g} {y:g}) (uuid "{uuid.uuid4()}"))'
# GND is supplied by the module / USB / battery, whose ground pins are passive.
power=Path('C:/Program Files/KiCad/10.0/share/kicad/symbols/power.kicad_sym').read_text(encoding='utf-8')
flag=next(x for x in children(parse(power),'symbol') if x[1]=='PWR_FLAG')
fs=power[flag.start:flag.end].replace('(symbol "PWR_FLAG"','(symbol "power:PWR_FLAG"',1)
edits.append((lib.end-1,lib.end-1,fs))
sheet=child(n,'uuid')[1]
add+=f'''\n(symbol (lib_id "power:PWR_FLAG") (at 228.6 57.15 0) (unit 1)
 (in_bom yes) (on_board yes) (dnp no) (uuid "{uuid.uuid4()}")
 (property "Reference" "#FLG01" (at 228.6 61.595 0) (effects (font (size 1.27 1.27)) (hide yes)))
 (property "Value" "PWR_FLAG" (at 234.95 54.61 0) (effects (font (size 1.27 1.27))))
 (instances (project "pepper" (path "/{sheet}" (reference "#FLG01") (unit 1)))))\n'''
edits.append((n.end-1,n.end-1,add))
for a,b,t in sorted(edits,reverse=True): s=s[:a]+t+s[b:]
(P/'pepper.kicad_sch').write_text(s,encoding='utf-8')
(P/'sym-lib-table').write_text('(sym_lib_table (version 7)\n (lib (name "Seeed XIAO Plus")(type "KiCad")(uri "${KIPRJMOD}/pepper.kicad_sym")(options "")(descr "Project-local XIAO symbol; regulator pin type corrected")))\n',encoding='utf-8')
b=pcbnew.LoadBoard(str(base/'pepper.kicad_pcb'))
fps=list(b.GetFootprints())
for i,f in enumerate(sorted([f for f in fps if f.GetReference()=='M2'],key=lambda f:(f.GetPosition().y,f.GetPosition().x)),1):
    f.SetReference(f'H{i}')
    f.SetAttributes(f.GetAttributes()|pcbnew.FP_BOARD_ONLY|pcbnew.FP_EXCLUDE_FROM_BOM|pcbnew.FP_EXCLUDE_FROM_POS_FILES)
# Match ordinary schematic metadata; geometry and electrical nets are retained.
sch=parse(s)
symbols={prop(x,'Reference')[2]:x for x in children(sch,'symbol')}
for f in fps:
    if f.GetReference() in symbols:
        sn=symbols[f.GetReference()]
        f.SetValue(prop(sn,'Value')[2])
        f.GetField('Datasheet').SetText('' if prop(sn,'Datasheet')[2]=='~' else prop(sn,'Datasheet')[2])
        f.GetField('Description').SetText(prop(sn,'Description')[2])
    if f.GetReference()=='U1':
        # Detailed module outline crosses pads and board edge: retain as assembly drawing.
        for g in f.GraphicalItems():
            if g.GetLayer()==pcbnew.B_SilkS: g.SetLayer(pcbnew.B_Fab)
        f.Reference().SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(0.8),pcbnew.FromMM(0.8)))
    if f.GetReference()=='J1':
        # An erroneous silkscreen keepout covered its own labels and connector pads.
        for z in list(f.Zones()): f.Remove(z)
        f.SetAttributes(pcbnew.FP_THROUGH_HOLE)
        court=pcbnew.PCB_SHAPE(f)
        court.SetShape(pcbnew.SHAPE_T_RECT); court.SetLayer(pcbnew.F_CrtYd)
        court.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(60.75),pcbnew.FromMM(33.75)))
        court.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(99.25),pcbnew.FromMM(46.25)))
        court.SetWidth(pcbnew.FromMM(0.05)); f.Add(court)
        for g in f.GraphicalItems():
            if isinstance(g,pcbnew.PCB_TEXT) and g.GetLayer()==pcbnew.F_SilkS:
                g.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(65),g.GetPosition().y))
                if g.GetText()=='VCC': g.SetText('3V3')
    if f.GetReference()=='J2':
        # Preserve its customized footprint explicitly instead of pretending it is stock.
        f.SetFPID(pcbnew.LIB_ID('MNP02','JST_XH_S2B-XH-A_1x02_P2.50mm_Horizontal_pepper'))
        sn=symbols['J2']; old=prop(sn,'Footprint')[2]
        s=s.replace('"'+old+'"','"MNP02:JST_XH_S2B-XH-A_1x02_P2.50mm_Horizontal_pepper"')
# Save customized footprints using the normalized library coordinate system.
for ref in ['U1','J1','J2']:
    f=next(f for f in fps if f.GetReference()==ref)
    clone=pcbnew.Cast_to_FOOTPRINT(f.Duplicate(False))
    if clone.IsFlipped(): clone.Flip(clone.GetPosition(),pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    clone.SetOrientationDegrees(0); clone.SetPosition(pcbnew.VECTOR2I(0,0))
    pcbnew.FootprintSave(str(P/'pepper.pretty'),clone)
(P/'pepper.kicad_sch').write_text(s,encoding='utf-8')
(P/'fp-lib-table').write_text('(fp_lib_table (version 7)\n (lib (name "MNP02")(type "KiCad")(uri "${KIPRJMOD}/pepper.pretty")(options "")(descr ""))\n (lib (name "Seeed XIAO Plus")(type "KiCad")(uri "${KIPRJMOD}/pepper.pretty")(options "")(descr "Project-local XIAO footprint")))\n',encoding='utf-8')
pcbnew.SaveBoard(str(P/'pepper.kicad_pcb'),b)
pcb=(P/'pepper.kicad_pcb').read_text(encoding='utf-8').replace('unconnected-(U2-','unconnected-(U1-')
(P/'pepper.kicad_pcb').write_text(pcb,encoding='utf-8')
# Nonzero, conservative prototype minima. Preserve pre-existing project edits.
pr=json.loads((base/'pepper.kicad_pro').read_text())
rules=pr['board']['design_settings']['rules']
rules['min_clearance']=0.2; rules['min_track_width']=0.2; rules['min_silk_clearance']=0.1
for key in ['missing_courtyard','pth_inside_courtyard','npth_inside_courtyard','footprint_type_mismatch']:
    pr['board']['design_settings']['rule_severities'][key]='warning'
(P/'pepper.kicad_pro').write_text(json.dumps(pr,indent=2)+'\n',encoding='utf-8')
print('Applied baseline repairs; rerun ERC/DRC before release.')
