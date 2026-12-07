# 07 — 100% FOSS Hardware Toolchain (`build123d` + KiCad 10 + Blender 5.2.1 LTS) & ECAD↔MCAD Workflow

**Document Scope:** Setup, verification, and closed-loop **ECAD↔MCAD workflow** under [`ADR-0014`](../adr/0014-foss-build123d-kicad-blender-hardware-toolchain.md) (superseding legacy Fusion 360 / EAGLE MCP setup from `#6`), locking **`OwO Terminal S1-Audio (V3)`** (`78.0 × 67.0 × 50.0 mm`, `70.0 × 48.0 mm` PCB) and **`OwO Pad`** (`78.0 × 40.0 × 20.0 mm`, `72.0 × 34.5 mm` PCB) per [`ADR-0011`](../adr/0011-v3-rear-audio-s1-and-p0-hardware-locks.md) and [`ADR-0012`](../adr/0012-5pin-resistive-pogo-dock-id.md), Git-native plain-text archiving, **PCBWay** export validation, and the **ME-friend collaborative review workflow**. *(Filename `07-fusion-ecad-mcad-mcp-workflow.md` retained for link stability.)*

> **Zero-Cloud, Zero-GUI Policy (`ADR-0014` / `ADR-0015`):** Zero Autodesk accounts, zero Fusion 360 or EAGLE add-ins, zero GUI MCP bridges, and zero telemetry. Every MCAD build, ECAD ERC/DRC/Jobset run, STEP export, 2D CNC PDF render, and Blender BVH collision gate executes **100% locally and offline** via standard CLIs on Apple Silicon (`arm64`) and Linux CI, and is exposed to AI coding agents through standalone [`OwO-Workshop/owo-maker`](https://github.com/OwO-Workshop/owo-maker) (paired with [`OwO-Workshop/owo-print`](https://github.com/OwO-Workshop/owo-print) for local 3D printing and prototyping).

---

## 1. Local Apple Silicon (`arm64`) Toolchain Installation & Verification

| Tool | License | Install Command | Binary / Entrypoint | Role |
|---|---|---|---|---|
| **`build123d` + `cairosvg` + `pytest`** | `Apache-2.0` / `LGPL-3.0` / `MIT` | `uv sync --directory hardware` | `uv run --directory hardware python` | Parametric B-rep MCAD (`.py` → single-body `.step`, MJF `.3mf`/`.stl`, automated 2D CNC `.pdf`s) |
| **KiCad 10** (`10.0.8+`) | `GPLv3+` | `brew install --cask kicad` | `/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli` | Schematics, 4-layer Black & Gold PCBs, custom libraries, headless ERC/DRC/Gerber/BOM/CPL/STEP |
| **Blender 5.2.1 LTS** | `GPLv3+` | Pre-installed (`arm64` Metal GPU) | `/Applications/Blender.app/Contents/MacOS/Blender` | Read-only BVH collision gate (`cad_import_bridge.py`), macro QC plates, 4K heroes, Three.js `.glb` |
| **FreeCAD** (`1.1.4+`, optional) | `LGPL-2.1+` | `brew install --cask freecad` | `/Applications/FreeCAD.app` | Optional interactive `.step` viewer & section-cut inspection |

### Verification Smoke Tests

```bash
# 1. Sync and verify build123d + cairosvg + pytest natively on Apple Silicon (arm64)
uv sync --directory hardware
DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib uv run --directory hardware pytest test_foss_toolchain.py -v

# 2. Verify KiCad 10 headless CLI
/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli --version

# 3. Verify Blender 5.2.1 LTS headless binary
/Applications/Blender.app/Contents/MacOS/Blender --version | head -n 2
```

> **macOS `cairosvg` Dynamic Library Note:** `uv`-managed standalone CPython does not search `/opt/homebrew/lib` by default. Set `DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib` when generating 2D CNC PDFs with `cairosvg` (requires Homebrew `cairo`, e.g. `brew install cairo`). `build123d` and OpenCASCADE `OCP` import and export `.step` with zero extra environment variables.

---

## 2. KiCad 10 PCBWay 4-Layer Design Rules (`.kicad_dru`) & Custom Library Policy

Never route a single trace on default KiCad 2-layer rules. Commit one project-owned PCBWay 4-layer Black & Gold `.kicad_dru` ruleset under `hardware/ecad/rules/` and enforce every limit before routing:

| Constraint | Required OwO v1 Setting (PCBWay 4-Layer FR-4 `1.6 mm`, Black & Gold ENIG `2U"`) | Rationale / PCBWay Capability |
|---|---|---|
| **Stackup** | 4-Layer `1.6 mm` FR-4 `TG150+`: `F.Cu` (`1 oz`, Signal/USB) / `In1.Cu` (`0.5 oz`, Solid GND) / `In2.Cu` (`0.5 oz`, Power/Signal) / `B.Cu` (`1 oz`, Signal/GND) | Standard PCBWay 4-layer `1×7628` stackup; unbroken `In1.Cu` GND reference for `90 Ω` USB 2.0 pairs |
| **Clearance & Track** | Global **`≥ 0.127 mm` (`5 mil`)** (`0.10 mm` local fanout only for `0.3 mm` `FH35C` / `12-WSON` `LM27762`) | Zero manufacturing upcharge & high PCBA yield |
| **Edge & Hole Clearance** | Copper-to-`Edge.Cuts` **`≥ 0.30 mm`**; Copper-to-NPTH **`≥ 0.30 mm`** | Prevents edge burrs and NPTH short EQs |
| **Vias & Annular Ring** | Min signal via **`0.30 mm` drill / `0.60 mm` pad** (`≥ 0.15 mm` annular ring) | Zero microvia upcharge; IPC Class 2 breakout margin |
| **Black & Gold Mask & Finish** | **Matte Black LPI** (`≥ 0.127 mm` / `5 mil` minimum dam; gang-open only on `0.3 mm` `FH35C` / `0.4 mm` QFN per datasheet) + **ENIG `2U"`** + **White silkscreen** | Never HASL, never green solder mask; validated by `validate_pcbway_package.py` |
| **Net Classes** | `USB_DIFF_90` (`0.24 mm` W / `0.15 mm` gap on `F.Cu` over `In1.Cu` GND), `QSPI_50` (`33 Ω` series damping, `±2 mm` skew), `PWR_5V` / `PWR_3V3` (`≥ 0.50 mm` or zone pours) | Guarantees `90 Ω ±10%` USB 2.0 SI across Host → `USB2514B` → Port 1 / ESP32 / CP2102N / Port 4 Pogo |

**Project-Dedicated Custom Library (`OwO-Custom-Parts`):**
- Keep every schematic symbol and footprint in `hardware/ecad/libraries/OwO-Custom-Parts.kicad_sym` and `hardware/ecad/libraries/OwO-Custom-Parts.pretty/` (migrating from legacy `OwO-Custom-Parts.flbr` in `#72`/`#73`), verified pin-for-pin against official manufacturer datasheets in `hardware/datasheets/` with official 3D `.step` models attached.
- Populate `Manufacturer`, `MPN`, `Supplier`, `Supplier_PN`, and `DNP` symbol fields so `kicad-cli sch export bom` generates clean PCBWay turnkey BOMs directly.

---

## 3. Closed-Loop ECAD ↔ MCAD Sync Workflow (Zero Circular Dependencies!)

Because both **`build123d`** and **KiCad 10** are plain-text, Git-versioned, CLI-driven tools, ECAD↔MCAD synchronization is 100% deterministic, scriptable, and free of proprietary cloud circular-dependency deadlocks:

```mermaid
flowchart TD
    SPEC["Canonical Spec & Datums<br/>hardware/mcad/*/spec.py<br/>(World Origin X=0, Y=0, Z=0<br/>Locked ADR-0011 + ADR-0012 Coordinates)"]

    subgraph MCAD["Branch A: MCAD (build123d + cairosvg)"]
        M_BUILD["build123d Python Builders<br/>(Terminal V3 & OwO Pad Shells, Brass Bases,<br/>Diffuser Rims, 1018 Steel Keepers, MJF)"]
        M_OUT["Single-Body .step (AP214/AP242)<br/>MJF .3mf/.stl + 2D CNC .pdf Drawings"]
    end

    subgraph ECAD["Branch B: ECAD (KiCad 10 + kicad-cli)"]
        E_SRC["KiCad 10 Sources<br/>(.kicad_pro / .kicad_sch / .kicad_pcb<br/>+ OwO-Custom-Parts + pcbway.kicad_dru)"]
        E_OUT["kicad-cli Headless Gates<br/>(0 ERC, 0 DRC, PCBWay Jobset Gerbers/BOM/CPL,<br/>Assembly PDFs + 3D Populated PCB .step)"]
    end

    CHK["Automated Verification Gate<br/>1. build123d OpenCASCADE Interference Check<br/>2. Blender 5.2.1 LTS BVH Sweep (cad_import_bridge.py)<br/>3. validate_pcbway_package.py (GREEN)"]
    REL["PCBWay Release Bundle<br/>hardware/releases/<rev>/pcbway/{01..05}/"]

    SPEC -->|"Board Outline Edge.Cuts +<br/>Locked Connector Coordinates"| E_SRC
    SPEC -->|"Parametric Dimensions +<br/>Tolerance Stackups"| M_BUILD
    M_BUILD --> M_OUT
    E_SRC --> E_OUT
    M_OUT --> CHK
    E_OUT --> CHK
    CHK -->|"Clash or Violation? Fix Spec/Layout"| SPEC
    CHK -->|"0 Collisions + 0 ERC/DRC + GREEN"| REL
```

### Strict Execution Sequence

1. **Lock Datums in `spec.py`:** Define the shared world frame (`X = 0` symmetry plane, `Y = 0` dock seam, `Z = 0` desk plane; coplanar `Z = 4.50–6.70 mm` Diffuser Rim; co-leveled `Z = 7.30–8.90 mm` PCBs; `Z_pogo = 10.17 mm` contact centerline / `11.44 mm` insulator top for 5-pin `Mill-Max 829-22-005` / `399-10-105`; rear USB-C at `X = ±14.0, Z = 10.5 mm` Terminal and `X = -27.5, Z = 10.0 mm` Pad).
2. **Generate Mechanical Solids & Outlines (`build123d`):** Run `uv run --directory hardware python ...` to emit single-body `.step` files, MJF `.3mf`/`.stl`, and 2D CNC `.pdf` drawings (via `cairosvg`), plus board outline `.dxf` / coordinates for KiCad 10 `Edge.Cuts`.
3. **Run KiCad 10 ERC/DRC & Export 3D PCB `.step` (`kicad-cli`):**
   ```bash
   KICAD_CLI="/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"
   "$KICAD_CLI" sch erc --exit-code-violations --severity-error hardware/ecad/<board>/<board>.kicad_sch
   "$KICAD_CLI" pcb drc --exit-code-violations --severity-error hardware/ecad/<board>/<board>.kicad_pcb
   "$KICAD_CLI" pcb export step --subst-models --drill-origin -o <out>/<board>-3d.step hardware/ecad/<board>/<board>.kicad_pcb
   ```
4. **Run Automated 3D Clash & Blender BVH QC Gate:** Load both `build123d` mechanical `.step` solids and `kicad-cli` 3D PCB `.step` exports into OpenCASCADE interference tests and Blender 5.2.1 LTS via `cad_import_bridge.py` (`0` unintentional overlaps, `≤ 0.02 mm` coplanar light-bar step, worst-case USB-C plug hood sweep).
5. **Export & Validate PCBWay Release Pack (`GREEN`):**
   ```bash
   python3 .claude/skills/pcbway-package/scripts/validate_pcbway_package.py hardware/releases/<rev>/pcbway
   python3 .claude/skills/pcbway-package/scripts/validate_pcbway_package.py hardware/releases/<rev>/pcbway-pad
   ```

---

## 4. Repository Layout (`hardware/`)

All native sources are plain-text and committed directly in Git alongside open `.step` models and immutable PCBWay release packs (`CERN-OHL-P-2.0` for hardware sources; `Apache-2.0` for scripts):

```text
hardware/
├── pyproject.toml                               # Pinned build123d, cairosvg, pytest (uv)
├── uv.lock                                      # Deterministic cross-platform lockfile
├── BOM.md                                       # Locked Tier-1 BOM (source of truth for MPNs & pricing)
├── ecad/
│   ├── rules/                                   # PCBWay 4-layer Black & Gold .kicad_dru + .kicad_jobset
│   ├── libraries/                               # OwO-Custom-Parts.kicad_sym + OwO-Custom-Parts.pretty/
│   ├── owo-terminal/                            # KiCad 10 Terminal V3 Motherboard (.kicad_pro/.kicad_sch/.kicad_pcb)
│   └── owo-pad/                                 # KiCad 10 OwO Pad 2×1 PCB + 1.5 mm FR-4 Switch Plate
├── mcad/
│   ├── owo-terminal/                            # build123d Terminal V3 parametric scripts, .step, 2D .pdf, MJF .3mf
│   └── owo-pad/                                 # build123d OwO Pad parametric scripts, .step, 2D .pdf, MJF .3mf
├── blender/
│   ├── terminal-v3/cad_import_bridge.py         # Read-only STEP/GLB/OBJ CAD verification bridge
│   ├── owo-pad/cad_import_bridge.py             # Read-only STEP/GLB/OBJ CAD verification bridge
│   └── docked/build_docked_system.py            # Combined 78 × 107 × 50 mm docked BVH & render verifier
└── releases/
    └── <rev>/
        ├── pcbway/                              # Terminal V3 turnkey pack (01-pcb-pcba .. 05-mjf-prototype)
        └── pcbway-pad/                          # OwO Pad 2×1 turnkey pack (01-pcb-pcba .. 05-mjf-prototype)
```

---

## 5. ME-Friend Collaborative Review Workflow (100% Tool-Independent)

External Mechanical Engineers can inspect, measure, section, and redline `OwO Terminal V3` and `OwO Pad` with **zero Autodesk account or cloud login**:

1. **Open `.step` Solids (`AP214`/`AP242`):** Every PR commits single-body CNC `.step` parts and the full docked assembly `.step`, which open natively in **FreeCAD 1.1+**, SolidWorks, NX, Creo, Rhino, or any STEP viewer.
2. **Vector 2D CNC Drawings (`.pdf`) & Schematics (`.pdf`):** Automated `cairosvg` CNC 2D PDFs and `kicad-cli sch export pdf` vector schematics render directly in GitHub PR reviews for rapid redlining.
3. **Blender 5.2.1 LTS Macro QC Plates & Interactive `.glb`:** Headless Cycles macro plates and component-level `.glb` files provide instant visual verification of coplanar plinth alignment, USB-C boot clearances, and internal clearances.
