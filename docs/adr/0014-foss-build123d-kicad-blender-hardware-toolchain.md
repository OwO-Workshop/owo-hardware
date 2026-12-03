---
status: accepted
supersedes: ADR-0005 (Fusion 360 / Fusion Electronics / EAGLE toolchain section only; licensing, governance, and PCBWay turnkey fabrication remain in force)
---

# 100% FOSS Hardware Toolchain (`build123d` + KiCad 10 + Blender 5.2.1 LTS)

Mechanical CAD, PCB/schematic design, and visual/collision verification for the **OwO** hardware family (**OwO Terminal S1-Audio `V3`** and **`2×1` OwO Pad**) run on a **100% Free & Open Source, zero-cloud, zero-telemetry, offline-reproducible hardware toolchain** native to Apple Silicon (`arm64`) and Linux CI, targeting **PCBWay** turnkey fabrication:

1. **MCAD (Parametric B-Rep Solid Modeling & 2D CNC Drawings): `build123d` (`Apache-2.0`) + OpenCASCADE `OCP` via `uv` + optional FreeCAD (`LGPL-2.1+`)**
   - All manufacturable mechanical geometry (CNC `6061-T6` aluminum shells, `C36000` brass Weighted Bases, smoky polycarbonate Diffuser Rims, laser-cut `1018` steel magnet flux keepers, silicone desk feet, `1.5 mm` FR-4 switch plate, and MJF `HP PA12` fit-check shells) is authored as deterministic, code-reviewed Python scripts using **`build123d`** pinned in [`hardware/pyproject.toml`](../../hardware/pyproject.toml) and [`hardware/uv.lock`](../../hardware/uv.lock) (`build123d >= 0.9.0`, verified `0.13.0` with `cadquery-ocp-novtk 8.0.1.1.0` on `arm64`).
   - Scripts export single-body `ISO-10303-21` **STEP AP214/AP242** (`.step`) files for PCBWay CNC, `.3mf`/`.stl` meshes for MJF PA12 prototypes, and automated **2D CNC engineering drawing PDFs** via **`cairosvg`** (with `ISO 2768-m` / `ISO 2768-c` tolerances, boxed critical dimensions, thread callouts, anodize batch/racking notes, and masking callouts).
   - **FreeCAD** (`brew install --cask freecad`, verified `1.1.4` at `/Applications/FreeCAD.app`) is an optional local viewer/inspector for interactive section cuts and external ME-friend review—never a required build dependency.

2. **ECAD (Schematics, 4-Layer Black & Gold PCBs & Headless DRC/CAM): KiCad 10 (`GPLv3+`) + `kicad-cli`**
   - All schematics, 4-layer **Black & Gold** (`Matte Black LPI + ENIG 2U" + White silkscreen`) PCB layouts, and project-dedicated custom component libraries (`hardware/ecad/libraries/OwO-Custom-Parts.kicad_sym` + `OwO-Custom-Parts.pretty/`) live in plain-text Git-diffable **KiCad 10** formats (`.kicad_pro`, `.kicad_sch`, `.kicad_pcb`, `.kicad_dru`, `.kicad_jobset`), installed via `brew install --cask kicad` (`/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli`).
   - Headless **`kicad-cli`** runs deterministic ERC (`kicad-cli sch erc`), DRC (`kicad-cli pcb drc`), RS-274X Gerber + Excellon drill + BOM + CPL + vector Assembly PDF exports (`kicad-cli jobset run` / `pcb export`), and 3D `.step` PCB exports (`kicad-cli pcb export step`) for closed-loop ECAD↔MCAD clearance verification and PCBWay packaging.
   - Zero proprietary EAGLE/Fusion MCP servers (`fusion-electronics`, `fusion-mcad`) are required or permitted.

3. **Visual Verification, BVH Collision Gate & Digital Twin Assets: Blender 5.2.1 LTS (`GPLv3+`)**
   - Headless **Blender 5.2.1 LTS** (`/Applications/Blender.app/Contents/MacOS/Blender`, Apple Silicon Metal GPU) remains the read-only verification and rendering consumer via `cad_import_bridge.py` (`hardware/blender/terminal-v3/cad_import_bridge.py` and `hardware/blender/owo-pad/cad_import_bridge.py`).
   - Blender ingests frozen `.step` (via `uv run --with cascadio --with trimesh`), `.glb`, `.obj`, `.usd`, or `.stl` exports from `build123d` and `KiCad 10` to run automated BVH zero-collision checks, datum-drift assertions, macro QC plates, 4K hero renders, and Three.js `.glb` Digital Twin exports for `OwO Studio`.

## Preserved Decisions from `ADR-0005`

This ADR **supersedes only the Autodesk Fusion 360 / Fusion Electronics (EAGLE) toolchain section** of [`ADR-0005`](0005-fusion360-pcbway-and-open-licensing.md). All licensing, governance, and manufacturing vendor decisions from `ADR-0005` remain **unchanged and in force**:

- **Hardware License:** Full **CERN-OHL-P-2.0** (`LICENSE-HARDWARE`).
- **Software, Firmware & CAD Scripts License:** **Apache-2.0** (`LICENSE`), while compiled OwO Pad QMK/Vial `.uf2` binaries retain the **GPLv2 / `GPL-2.0-or-later`** compliance & Corresponding Source notice (`firmware/owo-pad/NOTICE-GPLv2.md`).
- **Contribution Governance:** No-CLA Inbound = Outbound (`CONTRIBUTING.md`, `SECURITY.md`, `TRADEMARK.md`).
- **Turnkey Fabricator:** **PCBWay** for 4-layer Black & Gold ENIG `2U"` PCB/PCBA, 3-axis CNC `6061-T6` aluminum shells, `C36000` brass Weighted Bases, frosted smoky polycarbonate Diffuser Rims, laser-cut `1018` steel keepers, and early MJF `HP PA12` prototypes.

## Context & Rationale

- **Account & Cloud Lock-In Elimination:** Autodesk Fusion 360 requires an active Autodesk cloud account, proprietary cloud project storage, GUI-only add-in activation, and closed binary `.f3d`/`.fsch`/`.fbrd` containers. Deleting the maintainer's Autodesk account makes Fusion 360 and Fusion Electronics unusable for ongoing engineering, community contributors, and automated CI.
- **True Open-Source Reproducibility:** `build123d` Python scripts and KiCad 10 S-expression files are 100% plain-text, code-reviewable in standard Git diffs, executable offline on Apple Silicon (`arm64`) and Linux GitHub Actions runners with zero logins or telemetry, and natively produce the exact same industry-standard manufacturing artifacts (`.step`, RS-274X Gerbers, Excellon drills, CSV/XLSX BOM, CPL, and 2D/Assembly `.pdf`s) required by PCBWay.
- **Native Apple Silicon Performance:** `build123d` (`cadquery-ocp-novtk` arm64 wheels), `KiCad 10` (universal `arm64` binary), `FreeCAD 1.1` (`arm64`), and `Blender 5.2.1 LTS` (`arm64` Metal GPU) all execute natively with zero Rosetta emulation.

## Considered Options

- **Keep Autodesk Fusion 360 + Fusion Electronics (`ADR-0005`):** Rejected — requires a proprietary Autodesk cloud account that the maintainer is deleting, blocks headless CI/agent automation behind GUI add-ins, and creates vendor lock-in for open-source builders.
- **Onshape + KiCad 10:** Rejected — Onshape is a proprietary cloud SaaS requiring accounts and internet access, violating the zero-cloud / offline-reproducible goal.
- **FreeCAD GUI-only + KiCad 10:** Rejected as the primary authoring workflow — binary `.FCStd` archives produce opaque Git diffs and are harder for automated verification and agents to review cleanly than deterministic `build123d` Python code. FreeCAD remains supported as an optional interactive `.step` inspector.
- **OpenSCAD + KiCad 10:** Rejected — OpenSCAD is mesh-based (CSG polygons) and cannot export native B-rep `.step` AP214/AP242 solids required by PCBWay 3-axis CNC machining.

## Consequences

- **Authority & Read-Only Boundaries:**
  - `build123d` Python modules under `hardware/mcad/` are the sole geometric master for all mechanical parts, tolerances, CNC `.step` exports, MJF `.3mf`/`.stl` meshes, and 2D CNC `.pdf` drawings.
  - **KiCad 10** projects under `hardware/ecad/` are the sole electrical master for schematics, 4-layer Black & Gold PCBs, `OwO-Custom-Parts` libraries, ERC/DRC gates, PCBWay Gerber/BOM/CPL outputs, and 3D PCB `.step` exports.
  - **Blender 5.2.1 LTS** (`hardware/blender/*/cad_import_bridge.py`) is strictly a read-only visual, BVH collision, and Digital Twin consumer—never an authoritative geometry editor once `build123d`/`KiCad` `.step` exports exist.
- **macOS `cairosvg` Dynamic Library Note:** When running `cairosvg` under `uv`-managed standalone CPython on Apple Silicon macOS, expose Homebrew's `libcairo.2.dylib` via `DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib` (e.g., `DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib uv run --directory hardware pytest`). `build123d` itself imports and exports `.step` with zero extra environment variables.
- **Phased Migration Hygiene:** Legacy Rev A `.sch`/`.brd`/`.fsch`/`.fbrd`/`.f3d` artifacts currently tracked in `hardware/ecad/` and `hardware/mcad/` remain valid for existing CI tests until follow-up migration tickets (`#11`, `#72`, `#73`, `#31`) replace them with native `build123d` and KiCad 10 sources; `validate_pcbway_package.py` stays 100% backwards-compatible across the transition because PCBWay deliverables (`.zip` RS-274X Gerbers + Excellon drills + BOM + CPL + Assembly PDFs + `FAB-NOTES.txt` + single-body `.step` + 2D CNC `.pdf`) are CAD-agnostic.
- **Zero-Telemetry / Zero-Cloud Guarantee:** Every local build, ERC/DRC check, STEP export, 2D PDF generation, Blender BVH sweep, and PCBWay package validation runs 100% offline with zero external accounts or API calls.
