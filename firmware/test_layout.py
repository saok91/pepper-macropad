"""Host tests: reports, handover, rollover, PCB mapping. No hardware simulation claims."""
import sys, unittest, xml.etree.ElementTree as ET
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent/'circuitpython'))
from layout import Reporter, KEYMAP, ROW_D, COL_D, SWITCHES, report_keys

class Keyboard:
    def __init__(self): self.held=set(); self.calls=0
    def release_all(self): self.held.clear(); self.calls+=1
    def release(self,*keys): self.held.difference_update(keys); self.calls+=1
    def press(self,*keys):
        self.held.update(keys); self.calls+=1
        assert len(self.held)<=6

class Tests(unittest.TestCase):
    def test_press_hold_release(self):
        r=Reporter();k=Keyboard();r.update(k,{0,4}); self.assertEqual(k.held,{83,95})
        calls=k.calls;r.update(k,{0,4});self.assertEqual(k.calls,calls)
        r.update(k,{4}); self.assertEqual(k.held,{95});r.update(k,set());self.assertFalse(k.held)
    def test_transport_handover(self):
        r=Reporter();a=Keyboard();b=Keyboard();r.update(a,{19});r.update(b,{19})
        self.assertFalse(a.held);self.assertEqual(b.held,{88})
        r.update(None,{19});self.assertFalse(b.held);r.update(a,set());self.assertFalse(a.held)
    def test_rollover_recovers(self):
        r=Reporter();k=Keyboard();held={0,1,2,3,4,5,6}
        r.update(k,held); self.assertEqual(len(k.held),6)
        held.remove(0);r.update(k,held);self.assertIn(KEYMAP[6],k.held)
    def test_unused_slots(self):
        self.assertEqual(report_keys({7,15,17}),())
        self.assertEqual(sorted(s for s in SWITCHES if s),list(range(1,18)))
    def test_pin_mapping_against_netlist(self):
        root=ET.parse(Path(__file__).resolve().parents[1]/'review/final/netlist.xml').getroot()
        nodes={(n.get('ref'),n.get('pin')):net.get('name') for net in root.findall('./nets/net') for n in net.findall('node')}
        for i,d in enumerate(ROW_D,1):self.assertEqual(nodes[('U1',str(d+1))],f'R{i}')
        # D7..D10 map U1 pins 8..11 in this project's symbol.
        for i,d in enumerate(COL_D,1):self.assertEqual(nodes[('U1',str(d+1))],f'C{i}')
        for slot,sw in enumerate(SWITCHES):
            if sw:
                self.assertEqual(nodes[(f'SW{sw}','1')],f'C{slot%4+1}')
                self.assertEqual(nodes[(f'D{sw}','1')],f'R{slot//4+1}')

if __name__=='__main__': unittest.main()
