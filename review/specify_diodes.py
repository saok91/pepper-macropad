"""Assign a purchasable SOD-123 switching diode to the existing diode positions."""
from pathlib import Path
import pcbnew
from sexpr import parse, children, prop
P=Path(__file__).resolve().parents[1]/'kicad/pepper'
p=P/'pepper.kicad_sch'; s=p.read_text(encoding='utf-8'); edits=[]
url='https://www.vishay.com/docs/86356/1n4148w.pdf'
for sym in children(parse(s),'symbol'):
    if prop(sym,'Reference')[2].startswith('D'):
        for key,val in [('Value','1N4148W'),('Datasheet',url)]:
            a=prop(sym,key); old=s[a.start:a.end]
            edits.append((a.start,a.end,old.replace('"'+a[2]+'"','"'+val+'"',1)))
for a,e,t in sorted(edits,reverse=True): s=s[:a]+t+s[e:]
p.write_text(s,encoding='utf-8')
b=pcbnew.LoadBoard(str(P/'pepper.kicad_pcb'))
for f in b.GetFootprints():
    if f.GetReference().startswith('D'):
        f.SetValue('1N4148W'); f.GetField('Datasheet').SetText(url)
pcbnew.SaveBoard(str(P/'pepper.kicad_pcb'),b)
