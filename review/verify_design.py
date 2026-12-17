"""Independent design-intent checks. Run with KiCad bundled Python after netlist export."""
from pathlib import Path
import json, hashlib, xml.etree.ElementTree as ET
import pcbnew
P=Path(__file__).resolve().parents[1]; out=P/'review/final'
b=pcbnew.LoadBoard(str(P/'kicad/pepper/pepper.kicad_pcb'))
fps={f.GetReference():f for f in b.GetFootprints()}
assert len(fps)==len(list(b.GetFootprints()))==48
netlist=ET.parse(out/'netlist.xml').getroot()
nets={}; nodes={}
for n in netlist.findall('./nets/net'):
    names={(p.get('ref'),p.get('pin')) for p in n.findall('node')}
    nets[n.get('name')]=names
    for pair in names: nodes[pair]=n.get('name')
layout=[(1,1),(1,2),(1,3),(1,4),(2,1),(2,2),(2,3),(3,1),(3,2),(3,3),(3,4),(4,1),(4,2),(4,3),(5,1),(5,3),(5,4)]
checks=[]
for i,(row,col) in enumerate(layout,1):
    assert nodes[(f'D{i}','1')]==f'R{row}'
    assert nodes[(f'SW{i}','1')]==f'C{col}'
    assert nets[nodes[(f'D{i}','2')]]=={(f'D{i}','2'),(f'SW{i}','2')}
    checks.append(f'SW{i}: C{col} -> switch -> D{i} anode -> cathode -> R{row}')
expected={'1':'R5','2':'R4','3':'R3','4':'R2','5':'SDA','6':'SCL','7':'R1','8':'C4','9':'C3','10':'C2','11':'C1','12':'+3V3','13':'GND','27':'GND','32':'BAT','33':'GND'}
for pin,net in expected.items(): assert nodes[('U1',pin)]==net
for i,net in enumerate(['SDA','SCL','+3V3','GND'],1): assert nodes[('J1',str(i))]==net
assert nodes[('J2','1')]=='BAT' and nodes[('J2','2')]=='GND'
for ref,signal in [('R1','SDA'),('R2','SCL')]:
    assert nodes[(ref,'1')]==signal and nodes[(ref,'2')]=='+3V3'
    assert fps[ref].GetValue()=='4.7k'
    assert fps[ref].GetFPID().GetLibItemName()=='R_0805_2012Metric'
    assert fps[ref].GetAttributes() & pcbnew.FP_DNP
    assert fps[ref].GetLayer()==pcbnew.B_Cu
for ref,value,net in [('C1','1uF','BAT'),('C2','100nF','+3V3'),('C3','4.7uF','+3V3')]:
    assert nodes[(ref,'1')]==net and nodes[(ref,'2')]=='GND'
    assert fps[ref].GetValue()==value
    assert fps[ref].GetFPID().GetLibItemName()=='C_0805_2012Metric'
    assert not (fps[ref].GetAttributes() & pcbnew.FP_DNP)
    assert fps[ref].GetLayer()==pcbnew.B_Cu
for f in fps.values():
    for pad in f.Pads():
        pair=(f.GetReference(),pad.GetNumber())
        if pair in nodes: assert pad.GetNetname().replace('{slash}','/')==nodes[pair].replace('{slash}','/'),pair
original=pcbnew.LoadBoard(str(P/'review/baseline/pepper.kicad_pcb'))
old={f.GetReference():f for f in original.GetFootprints() if f.GetReference()!='M2'}
for ref,f in old.items():
    now=fps[ref]
    if ref=='J2':
        assert now.GetFPID().GetLibItemName()=='JST_PH_B2B-PH-SM4-TB_1x02-1MP_P2.00mm_Vertical'
        assert now.GetLayer()==pcbnew.B_Cu and now.GetValue()=='B2B-PH-SM4-TB'
        assert sorted((p.GetNumber(),*pcbnew.ToMM(p.GetPosition()),p.GetNetname()) for p in now.Pads())==[
            ('1',84,39,'BAT'),('2',86,39,'GND'),('MP',81.6,41.25,''),('MP',88.4,41.25,'')]
        assert all(p.GetAttribute()==pcbnew.PAD_ATTRIB_SMD for p in now.Pads())
        continue
    dx=pcbnew.FromMM(-1.5) if ref=='J1' else 0
    for before,after in zip(f.Pads(),now.Pads()):
        assert before.GetNumber()==after.GetNumber()
        if ref in ('SW11','SW17'):
            assert now.GetPosition()==f.GetPosition() and now.GetOrientationDegrees()==90
            assert now.GetFPID()==fps['SW15'].GetFPID()
            pivot=now.GetPosition()
            offset=before.GetPosition()-pivot
            assert after.GetPosition()-pivot==pcbnew.VECTOR2I(offset.y,-offset.x)
            assert after.GetOrientationDegrees()==90
        elif ref=='U1' and after.GetNumber() in ('32','33'):
            x=45110445 if after.GetNumber()=='32' else 43110445
            assert (after.GetPosition().x,after.GetPosition().y)==(x,45036980)
        else:
            assert after.GetPosition().x-before.GetPosition().x==dx
            assert after.GetPosition().y==before.GetPosition().y
        assert before.GetSize()==after.GetSize() and before.GetDrillSize()==after.GetDrillSize()
        assert before.GetLayerSet().FmtBin()==after.GetLayerSet().FmtBin()
bb=b.GetBoardEdgesBoundingBox(); ob=original.GetBoardEdgesBoundingBox()
assert bb.GetPosition()==ob.GetPosition() and bb.GetSize()==ob.GetSize()
assert len([z for z in b.Zones() if z.GetIsRuleArea()])==1
erc=json.loads((out/'erc.json').read_text()); drc=json.loads((out/'drc.json').read_text())
assert not any(s['violations'] for s in erc['sheets'])
assert not drc['unconnected_items'] and not drc['schematic_parity']
assert not drc['violations'], drc['violations']
hashes={str(p.relative_to(P)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (P/'kicad/pepper').glob('pepper.kicad_*') if p.suffix in ['.kicad_pcb','.kicad_sch','.kicad_pro']}
result={'status':'PASS_WITH_ASSEMBLY_CONDITIONS','matrix':checks,'pad_geometry':'J1 shifted left 1.5 mm, U1 BAT/GND centered on Seeed Plus v1.1, J2 vertical SMD PH','erc':0,'drc_errors':0,'drc_warnings':0,'unconnected':0,'parity':0,'source_sha256':hashes}
result['vertical_2u']='SW11 and SW17 rotated 90 degrees CCW as viewed from front, centres unchanged'
result['oled_pullups']={'R1':'SDA to +3V3, 4.7k, 0805, DNP','R2':'SCL to +3V3, 4.7k, 0805, DNP'}
result['decoupling']={'C1':'1uF BAT-GND','C2':'100nF +3V3-GND; ground via','C3':'4.7uF +3V3-GND','package':'0805 X5R/X7R >=10V; fitted'}
(out/'verification.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
