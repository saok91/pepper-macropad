"""Clear a conservative antenna region at the non-USB end of the XIAO.
This is a layout improvement, not RF certification or a vendor keepout specification.
"""
from pathlib import Path
import pcbnew
P=Path(__file__).resolve().parents[1]/'kicad/pepper'
b=pcbnew.LoadBoard(str(P/'pepper.kicad_pcb'))
def pt(x,y): return pcbnew.VECTOR2I(pcbnew.FromMM(x),pcbnew.FromMM(y))
remove={'2f0803b4-86b1-4f0a-baa8-01da9297fc49','b7141e20-2243-4a72-b171-c6bc0a513e09','4efd90dd-4dd1-4b81-aad9-eb7f576d3b06'}
tracks=[t for t in b.GetTracks() if t.m_Uuid.AsString() in remove]
assert len(tracks)==3, 'One-time repair; baseline tracks must exist'
net=tracks[0].GetNetCode()
for t in tracks: b.Remove(t)
for x,y in [(40.5,39.75),(54.75,50.75)]:
    v=pcbnew.PCB_VIA(b); v.SetPosition(pt(x,y)); v.SetWidth(pcbnew.FromMM(.6)); v.SetDrill(pcbnew.FromMM(.3)); v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetLayerPair(pcbnew.F_Cu,pcbnew.B_Cu); v.SetNetCode(net); b.Add(v)
points=[(40.5,39.75),(48,39.75),(54.75,46.5),(54.75,50.75)]
for a,c in zip(points,points[1:]):
    t=pcbnew.PCB_TRACK(b); t.SetStart(pt(*a)); t.SetEnd(pt(*c)); t.SetLayer(pcbnew.F_Cu); t.SetWidth(pcbnew.FromMM(.2)); t.SetNetCode(net); b.Add(t)
z=pcbnew.ZONE(b); z.SetIsRuleArea(True); z.SetZoneName('XIAO antenna - verify RF in assembled case')
ls=pcbnew.LSET(); ls.AddLayer(pcbnew.F_Cu); ls.AddLayer(pcbnew.B_Cu); z.SetLayerSet(ls)
z.SetDoNotAllowZoneFills(True); z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True); z.SetDoNotAllowPads(True); z.SetDoNotAllowFootprints(False)
poly=z.Outline(); poly.NewOutline()
for x,y in [(37.5,46.8),(50.5,46.8),(50.5,52),(37.5,52)]: poly.Append(pcbnew.FromMM(x),pcbnew.FromMM(y))
b.Add(z); pcbnew.SaveBoard(str(P/'pepper.kicad_pcb'),b)
