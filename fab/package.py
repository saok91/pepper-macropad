"""Package the verified prototype exports; never silently package a changed PCB."""
from pathlib import Path
import hashlib, json, zipfile, re, subprocess, tempfile, shutil, os
from datetime import date

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'fab'
# Export from the checked board each time. Never reuse stale Gerbers.
cli = os.getenv('KICAD_CLI') or shutil.which('kicad-cli') or 'C:/Program Files/KiCad/10.0/bin/kicad-cli.exe'
board = ROOT/'kicad/pepper/pepper.kicad_pcb'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
verified = json.loads((ROOT/'review/final/verification.json').read_text())
for path, digest in verified['source_sha256'].items():
    assert sha(ROOT/path) == digest, f'Source changed since checks: {path}'
staging = tempfile.TemporaryDirectory(dir=OUT, prefix='.export-')
SRC = Path(staging.name)
for args in (['gerbers','-l','F.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,Edge.Cuts','--subtract-soldermask'],
             ['drill','--excellon-separate-th']):
    subprocess.run([cli,'pcb','export',*args,'-o',str(SRC)+os.sep,str(board)],check=True)
extensions = {'.gbl','.gbs','.gbo','.gm1','.gtl','.gts','.gto','.gbrjob','.drl'}
files = sorted(p for p in SRC.iterdir() if p.suffix in extensions)
assert len(files) == 10
def drill_counts(path):
    counts, sizes, current = {}, {}, None
    for line in path.read_text().splitlines():
        tool = re.match(r'^T(\d+)C([\d.]+)', line)
        if tool:
            sizes[tool[1]] = float(tool[2]); counts[tool[1]] = 0
        elif re.fullmatch(r'T\d+', line):
            current = line[1:]
        elif re.match(r'^X[-\d.]+Y[-\d.]+$', line):
            assert current in counts
            counts[current] += 1
    return {str(sizes[t]): n for t,n in counts.items()}
pth = drill_counts(SRC/'pepper-PTH.drl')
npth = drill_counts(SRC/'pepper-NPTH.drl')
assert pth == {'0.3':25,'1.0':4}, pth
assert npth == {'2.2':6,'3.05':34,'4.0':17}, npth
copper=(SRC/'pepper-B_Cu.gbl').read_text()
# Check actual drill and copper coordinates for both rotated hot-swap sockets.
holes=(SRC/'pepper-NPTH.drl').read_text().splitlines()
for drill in ('X90.17Y-86.995','X92.71Y-93.345','X90.17Y-125.095','X92.71Y-131.445'):
    assert drill in holes,drill
for pad in ('X92710000Y-96620000','X90170000Y-83693000',
            'X92710000Y-134720000','X90170000Y-121793000'):
    assert pad+'D03*' in copper,pad
for flash in ('X45110445Y-45036980D03*','X43110445Y-45036980D03*',
              'X84000000Y-39000000D03*','X86000000Y-39000000D03*',
              'X81600000Y-41250000D03*','X88400000Y-41250000D03*'):
    assert flash in copper,flash
assert not verified['drc_warnings']
manifest = {'status':'PROTOTYPE_WITH_ASSEMBLY_CONDITIONS','date':date.today().isoformat(),
    'source_sha256':verified['source_sha256'],
    'files_sha256':{p.name:sha(p) for p in files},
    'erc':verified['erc'],'drc_errors':verified['drc_errors'],
    'drc_warnings':verified['drc_warnings'],'unconnected':verified['unconnected'],
    'parity':verified['parity'],'PTH':pth,'NPTH':npth}
readme = '''PEPPER - PROTOTYPE ONLY
SW11/SW17 rotated 90 degrees CCW from front. Use joined vertical 2u plate.
2-layer FR4 PCB, 1.6 mm thick; 76.2 x 118.109625 mm.
Track/space 0.2/0.2 mm, min drill 0.3 mm, via 0.6 mm, copper-edge 0.5 mm.
Both-side solder mask and silkscreen. Confirm process with fabricator.
PTH and NPTH drill files are separate. Do NOT plate NPTH holes.
No solder paste, stencil, placement or assembly order included.
ERC 0; DRC errors 0; unconnected 0; schematic parity 0.
J2 is now JST B2B-PH-SM4-TB, PHR-2 lead, pin 1 BAT+, pin 2 GND. Verify polarity.
Mount OLED raised and insulated; flat mounting is not acceptable.
XIAO Plus underside battery pads need suitable soldering/reflow.
Use a protected 1S 4.2 V LiPo or correctly wired external PCM.
R1/R2 4.7k are DNP unless OLED lacks suitable I2C pull-ups.
Physical component fit, plate coupon and hardware/RF validation required.
See project docs/assembly.md, review/README.md and plate/README.md.
This is not a production release or a claim of physically tested hardware.
'''
archive = OUT/'pepper-prototype.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
    for p in files: z.write(p,p.name)
    z.writestr('MANIFEST.json',json.dumps(manifest,indent=2)+'\n')
    z.writestr('READ-ME-FIRST.txt',readme)
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    for p in files: assert hashlib.sha256(z.read(p.name)).hexdigest() == sha(p)
(OUT/'MANIFEST.json').write_text(json.dumps(manifest,indent=2)+'\n')

# Keep the upload limited to the seven production layers and two NC drills.
esys = OUT/'pepper-esys.zip'
upload = {
    'G_Pepper.GTL': 'pepper-F_Cu.gtl',
    'G_Pepper.GBL': 'pepper-B_Cu.gbl',
    'G_Pepper.GTS': 'pepper-F_Mask.gts',
    'G_Pepper.GBS': 'pepper-B_Mask.gbs',
    'G_Pepper.GTO': 'pepper-F_Silkscreen.gto',
    'G_Pepper.GBO': 'pepper-B_Silkscreen.gbo',
    'G_Pepper.GKO': 'pepper-Edge_Cuts.gm1',
    'Pepper-PTH.TXT': 'pepper-PTH.drl',
    'Pepper-NPTH.TXT': 'pepper-NPTH.drl',
}
with zipfile.ZipFile(esys, 'w', zipfile.ZIP_DEFLATED) as z:
    for name, src in upload.items():
        z.write(SRC/src, name)
with zipfile.ZipFile(esys) as z:
    assert z.testzip() is None and z.namelist() == list(upload)
    for name, src in upload.items():
        assert hashlib.sha256(z.read(name)).hexdigest() == manifest['files_sha256'][src]
result = {'esys_archive':esys.name, 'esys_sha256':sha(esys), 'esys_files':len(upload),
    'status':'PASS','archive':archive.name,'archive_sha256':sha(archive),
    'verified_export_files':len(files),'PTH':pth,'NPTH':npth,
    'limitation':'Archive integrity and drill counts checked; factory CAM/physical tests not performed.'}
(OUT/'package_checks.json').write_text(json.dumps(result,indent=2)+'\n')
staging.cleanup()
print(json.dumps(result,indent=2))
