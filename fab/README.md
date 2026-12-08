# Pepper prototype fabrication — 2026-12-08

`pepper-prototype-2026-12-08.zip` contains bare PCB Gerbers and separate plated/non-plated Excellon drills. It is a **prototype package**, subject to [assembly conditions](../docs/assembly.md), not a claim of tested production hardware. Plate cutting files are separate in [plate](../plate/README.md); do not send them as PCB copper layers.

- 2 copper layers, FR4, board thickness 1.6 mm; outline 76.2 × 118.109625 mm.
- Design rules: track/clearance at least 0.2/0.2 mm, copper-to-edge 0.5 mm, smallest drill 0.3 mm, via diameter 0.6 mm. Fabricator must confirm its process supports these.
- Solder mask both sides; silkscreen both sides. 1 oz copper and lead-free HASL or ENIG are reasonable prototype quote options; no controlled impedance requirement is specified. Finish selection does not replace verifying XIAO underside pad soldering.
- 31 PTH drill hits: 25 × 0.3 mm vias, 6 × 1.0 mm header pins. 57 NPTH hits: 6 × 2.2 mm, 34 × 3.05 mm, 17 × 4.0 mm. **Do not plate NPTH switch/mounting holes.**
- No stencil/assembly order or placement files are included. Arrange XIAO underside battery-pad assembly with the assembler. DNP pull-ups R1/R2 depend on the actual OLED.
- Current electrical verification: ERC 0, DRC errors 0, unconnected 0, schematic parity 0. Two `pth_inside_courtyard` warnings concern battery connector tails below the raised OLED. They remain intentionally visible, with no waivers hiding them.

The ZIP includes `MANIFEST.json` with source and output SHA-256 hashes and `READ-ME-FIRST.txt`. `package_checks.json` records archive integrity, drill counts and agreement with the tested PCB hash. Regenerate the checks and fabrication exports before packaging any later PCB edits.

Rebuild this exact package from the already exported files using `python fab/package.py`. This script deliberately fails if current KiCad source hashes differ from the tested hashes; it does **not** export fresh Gerbers. The manufacturing export directory is `review/fabrication-preview`.

Before ordering: confirm raised/insulated OLED mounting, protected 1S battery wiring, Plus and connector footprints against actual parts, factory capabilities, and the plate coupon fit. Enclosure design is deferred. Hardware functionality and BLE range require a built sample.
