# pepper – Custom Macropad PCB

This repository contains the **source design files** for **pepper**, a custom mechanical macropad designed using **KiCad**.

## Repository Contents

### Source files (tracked)
These files are the **source of truth** for the design and are version-controlled:

- `kicad/pepper/pepper.kicad_sch` – Schematic
- `kicad/pepper/pepper.kicad_pcb` – PCB layout
- `kicad/pepper/pepper.kicad_pro` – KiCad project configuration
- `plate/` – 1.5 mm plate and physical fit coupon, DXF/SVG and geometry checks
- `firmware/` – CircuitPython USB/BLE prototype and host tests
- `docs/` – Parts, ordering, assembly and bench validation instructions

### Generated files (ignored)
The following files are intentionally **not tracked** via `.gitignore`:

- 3D exports: `*.stl`, `*.step`, `*.stp`, `*.wrl`, `*.obj`
- Fabrication outputs: Gerbers, drills, pick-and-place files
- KiCad autosave, backup, and cache files
- BOM exports (`.csv`, `.xlsx`)
- OS / editor temporary files

Generated outputs may be shared separately (e.g. releases) when the design is ready.

## Tools

- **EDA**: KiCad 10.0 (reviewed and saved with 10.0.4)
- **Version control**: Git

## Project Status

- Work in progress (WIP)
- Electrical file checks pass; prototype fabrication files available with explicit assembly conditions
- Physical fit, hardware/firmware and RF validation remain necessary before production release

## Pre-fabrication review

The schematic and board have been corrected and checked with KiCad 10.0.4.
See [the review and assembly conditions](review/README.md) before ordering.
Electrical checks pass; two explicit OLED/battery-connector assembly warnings remain.
Run `pwsh -NoProfile -File review/run-checks.ps1` to repeat the checks.

## Notes

- [Prototype fabrication package](fab/README.md), [plate](plate/README.md), [shopping links](docs/parts-and-ordering.md), [assembly](docs/assembly.md)
- Do not manufacture or modify outputs without validating against the KiCad source files

## License

TBD
