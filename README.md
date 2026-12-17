# <img src="docs/pepper.svg" width="36" alt=""> Pepper – Custom Macropad PCB

«فلفل نبین چه ریزه، بشکن ببین چه تیزه»

This repository contains the **source design files** for **pepper**, a custom mechanical macropad designed using **KiCad**.

## Repository Contents

### Source files (tracked)
Use stable filenames for current files. Keep superseded designs in Git history. Retain separate files for distinct fabrication formats and undecided design options.

- `kicad/pepper/pepper.kicad_sch` – Schematic
- `kicad/pepper/pepper.kicad_pcb` – PCB layout
- `kicad/pepper/pepper.kicad_pro` – KiCad project configuration
- [Printable enclosure](case/README.md) and [board review](review/README.md)
- `plate/` – 1.5 mm plate and physical fit coupon, DXF/SVG and geometry checks
- `firmware/` – CircuitPython USB/BLE prototype and host tests
- `docs/` – Parts, ordering, assembly and bench validation instructions

### Current outputs

- [ESYS upload](fab/pepper-esys.zip) and [general fabrication package](fab/pepper-prototype.zip) contain the same board in different formats.
- [Plate choices](plate/README.md) and [enclosure choices](case/README.md) cover the open and framed assemblies.
- [Electrical checks](review/README.md) and [build instructions](fab/README.md) describe how to regenerate the outputs.

### Local files (ignored)
The following files are intentionally **not tracked** via `.gitignore`:

- 3D exports outside `case/print/`: `*.stl`, `*.step`, `*.stp`, `*.wrl`, `*.obj`
- Loose Gerbers, drills, pick-and-place files and temporary exports
- KiCad autosave, backup, and cache files
- BOM exports (`.csv`, `.xlsx`)
- OS / editor temporary files

The optional 3D preview is generated locally by `python kicad/preview_3d.py` with the switch models installed. Edit the board in `kicad/pepper/`.

## Tools

- **EDA**: KiCad 10.0 (reviewed and saved with 10.0.4)
- **Version control**: Git

## Project Status

- Work in progress (WIP)
- Electrical file checks pass; prototype fabrication files available with explicit assembly conditions
- Physical fit, hardware/firmware and RF validation remain necessary before production release

## Pre-fabrication review

The schematic and board have been corrected and checked with KiCad 10.0.4.
See [the Plus and connector audit](review/plus.md) before ordering.
ERC and DRC pass without warnings. J2 uses JST PH 2 mm with pin 1 positive.
Run `pwsh -NoProfile -File review/run-checks.ps1` to repeat the checks.

## Notes

- [Prototype fabrication package](fab/README.md), [plate](plate/README.md), [shopping links](docs/parts-and-ordering.md), [assembly](docs/assembly.md)
- Do not manufacture or modify outputs without validating against the KiCad source files

## License

TBD
