"""Move OLED 1.5 mm left to clear the mounting screw courtyard."""
from pathlib import Path
import pcbnew
P=Path(__file__).resolve().parents[1]/'kicad/pepper'
b=pcbnew.LoadBoard(str(P/'pepper.kicad_pcb'))
f=next(f for f in b.GetFootprints() if f.GetReference()=='J1')
assert pcbnew.ToMM(f.GetPosition().x)==80, 'One-time baseline move'
delta=pcbnew.VECTOR2I(pcbnew.FromMM(-1.5),0)
positions={(p.GetPosition().x,p.GetPosition().y) for p in f.Pads()}
for t in b.GetTracks():
    if t.m_Uuid.AsString()=='10f95d2e-9867-4794-9f45-b5fcb634be0a':
        b.Remove(t)
        continue
    for get,setter in [(t.GetStart,t.SetStart),(t.GetEnd,t.SetEnd)]:
        p=get()
        if (p.x,p.y) in positions: setter(p+delta)
f.Move(delta)
pcbnew.SaveBoard(str(P/'pepper.kicad_pcb'),b)
