# Parametric Mechanical CAD (`build123d`) & Tolerance Stackup Blueprint (`ADR-0014` / `ADR-0011`)

- **Document:** `06-fusion360-cad-and-tolerances.md` (Manufacturing Prep Track `06/10` — filename retained for link stability; migrated to `build123d` per [`ADR-0014`](../adr/0014-foss-build123d-kicad-blender-hardware-toolchain.md))
- **Toolchain (`ADR-0014`):** 100% FOSS **`build123d`** (`Apache-2.0`, OpenCASCADE `OCP` via `uv` in `hardware/pyproject.toml`) + automated **`cairosvg`** 2D CNC engineering `.pdf`s + optional **FreeCAD** viewer (zero Autodesk Fusion 360 / cloud lock-in).
- **Hardware Baseline:** Mechanical tolerance methodology originally established under [`ADR-0010`](../adr/0010-speakerless-s1-pure-02-slim-wedge.md) and superseded on envelope/audio/5-pin dock by [`ADR-0011`](../adr/0011-v3-rear-audio-s1-and-p0-hardware-locks.md) (`OwO Terminal S1-Audio V3` `78.0 × 67.0 × 50.0 mm` + `2×1` `OwO Pad` `78.0 × 40.0 × 20.0 mm` → `78.0 × 107.0 × 50.0 mm`) and [`ADR-0012`](../adr/0012-5pin-resistive-pogo-dock-id.md) (5-pin direct-solder pogo dock `Z_pogo = 10.17 mm` contact centerline / `11.44 mm` insulator top).
- **Target Fabricator:** PCBWay Turnkey 3-Axis CNC (`6061-T6` Aluminum, `C36000` Brass, Smoky `PC`) + MJF `HP PA12` Early Fit Prototypes + Sheet Laser (`1018` Steel) + FR-4 PCB Fab
- **Audience:** Mechanical Engineering (ME) peer review & `build123d` execution for Issues **`#8`** (Terminal Enclosure CAD) and **`#11`** (`OwO Pad` CAD)

> **Historical Derivation Note (`ADR-0010` → `ADR-0011` / `ADR-0012` / `ADR-0014`):** Sections 1.4–3.3 preserve the original `ADR-0010` tolerance-stackup derivation math verbatim as engineering reference. Active v1 production dimensions (`78.0 × 67.0 × 50.0 mm` Terminal V3 with rear micro-dot speaker grille + factory-sealed `Same Sky CES-693118-34L200`, zero DIY acoustic chamber, zero O-rings, `Ø8.0 × 3.0 mm` captive N52 magnets behind `0.50 mm` Al skin + bolted `1018` steel keeper, `X = -27.5 mm` Pad USB-C, co-leveled `Z = 7.30–8.90 mm` Black & Gold PCBs, and 5-pin resistive `POGO_DOCK_ID` at `Z_pogo = 10.17 mm` contact centerline / `11.44 mm` insulator top with zero Hall sensor) are governed by [`ADR-0011`](../adr/0011-v3-rear-audio-s1-and-p0-hardware-locks.md), [`ADR-0012`](../adr/0012-5pin-resistive-pogo-dock-id.md), and [`ADR-0014`](../adr/0014-foss-build123d-kicad-blender-hardware-toolchain.md).

---

## 1. Master Parametric Assembly Architecture (`build123d` Module Tree & Global Parameters)

### 1.1 Shared World Coordinate System (Single Source of Truth)

Every `build123d` part module, KiCad 10 board outline (`Edge.Cuts`), 3D `.step` export, and 2D drawing datum inherits one locked right-handed Cartesian origin:

| Axis | Origin (`0.00 mm`) | Positive Direction (`+`) | Mechanical Role |
|---|---|---|---|
| **`X`** | Bilateral symmetry centerplane (`Datum C`) | Right (viewer facing AMOLED) | `±39.0 mm` outer flanks; `X = ±16.5 mm` magnets; `X = ±14.0 mm` Terminal USB-C; `X = -26.0 mm` Pad USB-C |
| **`Y`** | Flush Terminal-to-Pad dock seam (`Datum B`) | Rearward into `OwO Terminal S1` | Terminal `Y ∈ [0.0, +58.0 mm]`; Pad `Y ∈ [-40.0, 0.0 mm]` |
| **`Z`** | Desk surface (`Z = 0.00 mm`) | Upward | Coplanar plinth `Z ∈ [0.0, 6.7 mm]`; Pad top `Z = 20.0 mm`; Terminal crown `Z = 47.0 mm` |

### 1.2 `build123d` Parametric Module & Assembly Hierarchy (`ADR-0014`)

Use a **shared Python parameter/datum module** imported by every part builder so changing any global dimension propagates deterministically across all 6 CNC parts, 2 laser-cut steel keepers, 1 FR-4 switch plate, MJF prototype variants, and both KiCad 10 exported 3D PCBs (`kicad-cli pcb export step`) with zero circular references and clean Git diffs.

```text
hardware/mcad/
├── owo-terminal/                           [Terminal V3 build123d Parametric Builder + Exports]
│   ├── terminal_mcad_spec.py               [Canonical Global Parameters + Datums (Single Source of Truth)]
│   ├── build_terminal_mcad.py              [Exports single-body .step + MJF .3mf/.stl + cairosvg 2D .pdf]
│   ├── OWO-V3-SHL-001.step                 [(1) V3 6061-T6 Alu Upper Shell — CNC]
│   ├── OWO-V3-BAS-001.step                 [(2) V3 C36000 Brass Weighted Base w/ Internal Ballast — CNC]
│   ├── OWO-V3-DIF-001.step                 [(3) V3 Smoky PC Diffuser Rim — CNC]
│   ├── OWO-V3-MAG-001.step                 [(7a) Terminal Steel Magnet Keeper — 1.0 mm 1018 Laser+Bend]
│   └── linked KiCad 3D PCB (.step)         [kicad-cli pcb export step: 70.0 × 48.0 × 1.6 mm Motherboard]
└── owo-pad/                                [OwO Pad 2×1 build123d Parametric Builder + Exports]
    ├── pad_mcad_spec.py                    [Canonical Pad Parameters + Shared Coplanar Plinth Datums]
    ├── build_pad_mcad.py                   [Exports single-body .step + MJF .3mf/.stl + cairosvg 2D .pdf]
    ├── OWO-PAD-SHL-001.step                [(4) OwO Pad 6061-T6 Alu Upper Shell — CNC]
    ├── OWO-PAD-BAS-001.step                [(5) OwO Pad C36000 Brass Base — CNC]
    ├── OWO-PAD-DIF-001.step                [(6) OwO Pad Smoky PC Diffuser Rim — CNC]
    ├── OWO-PAD-MAG-001.step                [(7b) Pad Steel Magnet Keeper — 1.0 mm 1018 Laser+Bend]
    ├── OWO-PAD-PLT-001.step                [(8) 1.5 mm Matte-Black FR-4 Switch Plate — PCB Fab]
    └── linked KiCad 3D PCB (.step)         [kicad-cli pcb export step: 72.0 × 34.5 × 1.6 mm Hot-Swap PCB]
```

### 1.3 Complete Custom & Linked Component Manifest

| ID | Part Number | Component Name | Material & Finish | Fab Process | Envelope (`mm`) |
|---|---|---|---|---|---|
| **(1)** | `OWO-S1-SHL-001` | `S1` Upper Shell (`35°` ramp, `6×` ribs) | `6061-T6` Alu, `#120` Bead Blast + Type II Matte Black | 3-Axis CNC | `78.0 × 58.0 × 40.3` (`Z=6.7–47.0`) |
| **(2)** | `OWO-S1-BAS-001` | `S1` Weighted Base w/ Internal Ballast | `C36000` Brass, `#120` Bead Blast + Matte Clear Coat | 3-Axis CNC | `78.0 × 58.0 × 6.3` (`3.5` ext skirt) |
| **(3)** | `OWO-S1-DIF-001` | `S1` Coplanar Diffuser Rim | Smoky-Grey `PC`, Fine-Frosted Matte (`#220`) | 3-Axis CNC | `76.8 × 56.8 × 2.2` (`Z=4.5–6.7`) |
| **(4)** | `OWO-PAD-SHL-001` | `OwO Pad` Smooth-Top Upper Shell | `6061-T6` Alu, `#120` Bead Blast + Type II Matte Black | 3-Axis CNC | `78.0 × 40.0 × 13.3` (`Z=6.7–20.0`) |
| **(5)** | `OWO-PAD-BAS-001` | `OwO Pad` Weighted Base | `C36000` Brass, `#120` Bead Blast + Matte Clear Coat | 3-Axis CNC | `78.0 × 40.0 × 5.8` (`3.5` ext skirt) |
| **(6)** | `OWO-PAD-DIF-001` | `OwO Pad` Coplanar Diffuser Rim | Smoky-Grey `PC`, Fine-Frosted Matte (`#220`) | 3-Axis CNC | `76.8 × 38.8 × 2.2` (`Z=4.5–6.7`) |
| **(7a/b)** | `OWO-S1/PAD-MAG-001` | `2×` Steel Magnet Backing Plates (U-Shunt) | `1.0 mm` `SPCC` / `AISI 1018` Steel, Bright Nickel/Zinc | Fiber Laser | `41.0 × 7.5 × 1.0` (center pogo relief) |
| **(8)** | `OWO-PAD-PLT-001` | `OwO Pad` Switch Plate (Rear-Cleared) | `1.5 mm` Matte-Black FR-4, ENIG Perimeter Accents | PCB Fab | `71.6 × 24.4 × 1.5` (`Z=11.9–13.4`) |
| **(9a)** | `OWO-S1-PCB-001` | Terminal Single Motherboard (Linked ECAD) | `1.6 mm` 4-Layer FR-4, Matte Black LPI + ENIG `2U"` | PCBWay SMT | `70.0 × 48.0 × 1.6` (`Z=7.3–8.9`) |
| **(9b)** | `OWO-PAD-PCB-001` | `OwO Pad` Hot-Swap PCB (Linked ECAD) | `1.6 mm` 4-Layer FR-4, Matte Black LPI + ENIG `2U"` | PCBWay SMT | `72.0 × 34.5 × 1.6` (`Z=7.3–8.9`) |

### 1.4 Master Parametric Table (`build123d` Spec Constants)

All baseline dimensions below live as typed Python constants in the `build123d` spec modules (updated to `ADR-0011` `78×67×50 mm` + `ADR-0012` 5-pin `Z_pogo = 10.17 mm` contact centerline / `11.44 mm` insulator top in active v1 builders).

#### A. Primary User Parameters (Locked `ADR-0010` Inputs)

| Parameter | Value | Unit | Drives / Propagation Scope |
|---|---:|---|---|
| `W_BODY` | `78.00` | `mm` | Shared width of all 6 CNC parts (`Terminal` & `Pad`) |
| `D_TERM` | `58.00` | `mm` | Terminal Shell, Brass Base, Diffuser Rim depth |
| `H_TERM` | `47.00` | `mm` | Terminal top crown height (`Z_max`) |
| `SLOPE_DEG` | `35.0` | `deg` | Terminal unbroken display ramp angle + Setup 3 fixture angle |
| `D_PAD` | `40.00` | `mm` | `OwO Pad` Shell, Brass Base, Diffuser Rim depth |
| `H_PAD` | `20.00` | `mm` | `OwO Pad` top deck & Terminal front vertical dock wall height |
| `Z_FOOT` | `1.00` | `mm` | Recessed silicone desk gap (`Z = 0.00..1.00 mm`) on BOTH units |
| `T_FOOT_RECESS` | `0.45` | `mm` | Brass base underside pocket depth (`1.45 mm` silicone pad → `1.00 mm` gap) |
| `Z_BRASS` | `3.50` | `mm` | Coplanar exterior satin-brass skirt height (`Z = 1.00..4.50 mm`) on BOTH units |
| `Z_DIFF` | `2.20` | `mm` | Coplanar smoky PC Diffuser Rim height (`Z = 4.50..6.70 mm`) on BOTH units |
| `INSET_DIFF` | `0.60` | `mm` | Architectural perimeter reveal inset of Diffuser Rim per side |
| `T_WALL_SHELL` | `2.50` | `mm` | Nominal CNC aluminum side/rear wall thickness (`1.35 mm` solid behind ribs) |
| `R_CORNER_EXT` | `1.80` | `mm` | External vertical corner radius on all 6 CNC parts |
| `CH_CNC_EXT` | `0.50` | `mm` | Hairline `45°` exterior CNC chamfer on shells |
| `Z_POGO` | `14.80` | `mm` | Dock centerline (`Mill-Max 829/399` + N52 magnets) |
| `X_MAG` | `16.50` | `mm` | Bilateral magnet center offset (`±16.50 mm`) |
| `D_MAG` | `6.00` | `mm` | N52 disc magnet nominal diameter (`Ø6.0 × 3.0 mm`) |
| `L_MAG` | `3.00` | `mm` | N52 disc magnet axial thickness |
| `T_MAG_WALL` | `0.45` | `mm` | Captive aluminum skin thickness in front of N52 magnets (zero exposed nickel) |
| `T_STEEL_SHUNT` | `1.00` | `mm` | SPCC/1018 laser-cut steel magnetic backing plate thickness |
| `D_STEP_TERM` | `1.00` | `mm` | Terminal female dock alignment recess depth (`Y = 0.00..+1.00 mm`) |
| `L_TONGUE_PAD` | `0.80` | `mm` | Pad male alignment tongue protrusion (`0.20 mm` axial relief gap) |
| `X_USBC_TERM` | `14.00` | `mm` | Terminal rear dual USB-C offset (`X = ±14.00 mm`) |
| `Z_USBC_TERM` | `10.50` | `mm` | Terminal rear USB-C centerline (`Z_PCB_TOP 8.90 + 1.60 mm`) |
| `X_USBC_PAD` | `-26.00` | `mm` | Pad standalone rear USB-C offset |
| `Z_USBC_PAD` | `10.00` | `mm` | Pad standalone rear USB-C centerline (`Z_PCB_PAD_TOP 8.40 + 1.60 mm`) |
| `W_AMOLED` | `51.56` | `mm` | `BOE B024JMV-N50-6DP0` bare panel & cover glass width |
| `H_AMOLED` | `38.72` | `mm` | `BOE B024JMV-N50-6DP0` bare panel & cover glass height |
| `T_AMOLED` | `0.90` | `mm` | Bare AMOLED module thickness (`±0.10 mm`) |
| `T_VHB` | `0.25` | `mm` | Die-cut `3M 4905/5915` perimeter VHB thickness (`±0.025 mm`) |
| `T_GLASS` | `0.55` | `mm` | Optical cover glass thickness (`0.50–0.70 mm` parametric) |
| `Y_KEYS` | `-22.50` | `mm` | `OwO Pad` 3-switch row centerline (`13.0 mm` rear bay, `8.0 mm` front rim) |
| `PITCH_MX` | `19.05` | `mm` | Standard MX center-to-center key pitch |
| `T_ANODIZE` | `0.015` | `mm` | Bilateral Type II anodize buildup allowance per face |
| `CLR_MJF_DELTA` | `0.18` | `mm` | Extra mating clearance applied ONLY in `03_PROTOTYPE_MJF_CONFIGS` |

#### B. Driven / Expression Parameters (Auto-Computed in Python / `build123d`)

| Parameter | Python Expression | Nominal (`mm`) | Purpose |
|---|---|---:|---|
| `Z_BRASS_TOP` | `Z_FOOT + Z_BRASS` | `4.50` | Exact coplanar Brass-to-Diffuser seam plane |
| `Z_DIFF_TOP` | `Z_BRASS_TOP + Z_DIFF` | `6.70` | Exact coplanar Diffuser-to-Shell mating plane (`Datum A`) |
| `H_RAMP_RISE` | `H_TERM - H_PAD` | `27.00` | Vertical rise of `35.0°` display ramp |
| `Y_RAMP_RUN` | `H_RAMP_RISE / tan(SLOPE_DEG)` | `38.56` | Horizontal run of `35.0°` ramp (`Y = 0.00..38.56 mm`) |
| `L_RAMP_SLOPE` | `H_RAMP_RISE / sin(SLOPE_DEG)` | `47.07` | Full inclined ramp face length (`4.18 mm` top/bot glass margins) |
| `D_CROWN_FLAT` | `D_TERM - Y_RAMP_RUN` | `19.44` | Flat top crown plateau depth (`Y = 38.56..58.00 mm`) |
| `W_DIFF_EXT` | `W_BODY - 2 * INSET_DIFF` | `76.80` | Diffuser Rim exterior width (both units) |
| `D_DIFF_TERM` | `D_TERM - 2 * INSET_DIFF` | `56.80` | Terminal Diffuser Rim exterior depth |
| `D_DIFF_PAD` | `D_PAD - 2 * INSET_DIFF` | `38.80` | `OwO Pad` Diffuser Rim exterior depth |
| `W_CAV_TERM` | `W_BODY - 2 * T_WALL_SHELL` | `73.00` | Terminal internal cavity width (`+1.5 mm/side` around `70 mm` PCB) |
| `D_CAV_TERM` | `D_TERM - 2 * T_WALL_SHELL` | `53.00` | Terminal internal cavity depth (`+2.5 mm/side` around `48 mm` PCB) |
| `Y_MAG_TERM_FRONT` | `D_STEP_TERM + T_MAG_WALL` | `1.45` | Front seating plane of Terminal N52 magnets |
| `Y_MAG_PAD_FRONT` | `L_TONGUE_PAD - T_MAG_WALL` | `+0.35` | Rear seating plane of Pad N52 magnets (inside male tongue) |
| `GAP_MAG_TOTAL` | `Y_MAG_TERM_FRONT - Y_MAG_PAD_FRONT` | `1.10` | Exact pole-to-pole magnetic air gap when flush-docked (`0.45+0.20+0.45`) |
| `D_POCKET_TIER1` | `T_GLASS + T_VHB + 0.03` | `0.83` | Outer glass ledge depth (`−0.03 mm` intentional micro-recess) |

### 1.5 ECAD-MCAD Synchronization Rules (`KiCad 10 ↔ build123d`)

1. **Mechanical Owns Board Outlines & Keepouts:** Export PCB outline `.dxf` / coordinates (`70.0 × 48.0 mm`, `R1.4` corners, `4× Ø2.7 mm` mounting holes for Terminal; `72.0 × 34.5 mm`, `R1.2` corners, `4× Ø2.3 mm` mounting holes for Pad) **from `build123d` spec modules** into KiCad 10 `Edge.Cuts` and verify via unit tests (`pytest`).
2. **Pinning Datums (Zero-Float Assembly):** On each PCB, specify **1 tight locating hole** (`Ø2.55 +0.05/−0.00 mm` on Terminal at `(-30.5, 10.0)`, `Ø2.05 +0.05/−0.00 mm` on Pad at `(-33.0, -13.0)`) mating to a stepped brass boss shoulder, plus `3×` standard clearance holes (`Ø2.70 mm` / `Ø2.30 mm`). This cuts PCB XY positional scatter from `±0.20 mm` down to **`±0.08 mm`** for exact USB-C and pogo alignment.
3. **3D Interference Gate:** Export populated 3D PCB `.step` via `kicad-cli pcb export step --subst-models` and run automated OpenCASCADE `build123d` boolean intersection checks + Blender 5.2.1 LTS BVH collision sweeps (`cad_import_bridge.py`). Mandatory clearance floors:
   - Terminal SMT max height (`Z = 12.1 mm` @ `ESP32-S3` shield `8.9 + 3.2`) vs. lowest AMOLED backing wall (`Z = 20.56 mm` @ `3.2 mm` ramp wall): **`≥ +8.4 mm`** vertical clearance.
   - Terminal `ESP32-S3-WROOM-1` gold meander antenna (`X ≈ -30.8 mm`) faces the `-X` smoky PC Diffuser Rim (`Z = 4.5–6.7 mm`) with **zero aluminum wall crossing the antenna keepout plane** below `Z = 6.7 mm` and `≥ 3.5 mm` internal air clearance to the `-X` cavity wall.
   - `OwO Pad` `GCT USB4105` (`X = -26.0, Z = 10.0 mm`) clears left inner wall (`X = -37.0 mm`) by **`+6.53 mm`** and clears the `Y = -11.0 mm` rear-cleared FR-4 switch plate edge by **`+3.0 mm`**.

---

## 2. 3-Axis CNC DFM & Machining Feature Audit (Zero 5-Axis Traps!)

### 2.1 Zero-Undercut Proof: Vertical Drop-In Captive Magnet Pockets

> **Critical 5-Axis Trap Eliminated:** In the Blender visual blowout (`build_blowout.py`), magnet bores were depicted as horizontal `Y`-axis holes. Milling a blind horizontal cylinder from the *inside* of a closed aluminum shell is an **impossible 3-axis undercut** requiring a right-angle head or EDM.

**3-Axis Production Solution (Both `S1` Terminal & `OwO Pad`):**
- Machine each magnet bay as a **vertical drop-in U-slot** (`W = 6.15 mm` along `X`, `D = 4.15 mm` along `Y` accommodating `3.00 mm` N52 disc + `1.00 mm` SPCC steel backing plate + `0.15 mm` epoxy/slip clearance) straight down along the **`-Z` spindle axis during Setup 1**, terminating at a flat top ceiling `Z = 17.85 mm` (`14.80 + 3.05 mm`).
- **Front skin integrity:** Leaves a continuous **`T_MAG_WALL = 0.45 ± 0.05 mm`** solid aluminum wall on the dock mating face — zero exposed nickel, zero pull-out risk, zero glue bleed onto Class-A surfaces.
- **Corner relief for flat magnet seating:** Milled with a **`Ø3.0 mm` endmill (`R1.50 mm` corners)** on the rear wall and **`R0.80 mm` (`Ø1.6 mm` cleanup pass)** on the front `Y = +1.45 mm` seating corners so the `Ø6.0 mm` disc contacts the `0.45 mm` front wall squarely across `>85%` of its face width.
- **Unified Horseshoe Flux Shunt (`2×` Steel Backing Plates — 1 Terminal + 1 Pad):** Because the `X = ±16.5 mm` magnets are opposite-pole keyed (`N`-Left / `S`-Right on Terminal; `S`-Left / `N`-Right on Pad), inserting **one continuous `1.0 mm` SPCC/1018 laser-cut U-bridge steel plate** across the rear of both pockets (notched in the center to clear the `X = 0` pogo window) locks both magnets axially against the `0.45 mm` skin, completes a **closed U-shaped magnetic return circuit (+25–35% holding force!)**, and drops in vertically during Step 1 with a dab of `Loctite 380` / `3M DP420` (no extra screws!).
- **`TI DRV5032` Hall-Sensor Flux Note:** Stop the Terminal steel backing plate bottom edge cleanly at **`Z = 11.60 mm`** (just under the `Z = 11.80 mm` magnet bottom) — leaving `DRV5032` at `X = -16.5, Y = 9.2, Z = 9.4 mm` in the unshielded lower fringe-flux zone where net field jumps `>2.5×` upon Pad docking. Calibrate `DRV5032FA` (`3.0 mT`) vs. `DRV5032FB` (`4.8 mT`) during the MJF prototype bench test before locking PCB SMT BOM!

### 2.2 Per-Part 3-Axis CNC Setup & Tooling Audit

| Part Number | Part Name | Pure 3-Axis Ops | Indexed 3+2 Setups | Tightest Endmill / Max `L/D` | Internal Corner Fillet Floor |
|---|---|---:|---:|---|---|
| **`OWO-S1-SHL-001`** | `S1` 6061-T6 Alu Upper Shell | **6 ops** *(3 fixtures)* | **3 setups** | `Ø1.5 mm` ribs (`L/D = 0.77`); `Ø3.0 mm` cavity (`L/D = 5.5` stepped) | Cavity **`R ≥ 2.0 mm`**; AMOLED pocket **`R = 0.8 mm`** reliefs |
| **`OWO-S1-BAS-001`** | `S1` C36000 Brass Weighted Base | **2 ops** | **2 setups** | `Ø3.0 mm` foot pocket & ballast (`L/D = 1.2`) | Pocket **`R ≥ 2.0 mm`** |
| **`OWO-S1-DIF-001`** | `S1` Smoky PC Diffuser Rim | **2 ops** | **2 setups** | `Ø3.0 mm` inner window (`L/D = 0.75`) | Inner corners **`R ≥ 2.0 mm`** |
| **`OWO-PAD-SHL-001`** | `OwO Pad` 6061-T6 Alu Shell | **3 ops** | **3 setups** | `Ø2.5 mm` key well / rear USB-C (`L/D = 2.0`) | Cavity **`R ≥ 2.0 mm`**; key well **`R = 1.5 mm`** |
| **`OWO-PAD-BAS-001`** | `OwO Pad` C36000 Brass Base | **2 ops** | **2 setups** | `Ø3.0 mm` floor & foot pockets (`L/D = 1.0`) | Pocket **`R ≥ 2.0 mm`** |
| **`OWO-PAD-DIF-001`** | `OwO Pad` Smoky PC Diffuser Rim | **2 ops** | **2 setups** | `Ø3.0 mm` inner window (`L/D = 0.75`) | Inner corners **`R ≥ 2.0 mm`** |
| **`OWO-S1/PAD-MAG-001`** | `2×` Steel Backing Plates | **0 CNC** *(1 laser op)* | — | Fiber laser cut (`1.0 mm` SPCC) | `R ≥ 0.5 mm` |
| **`OWO-PAD-PLT-001`** | `1.5 mm` FR-4 Switch Plate | **0 CNC** *(1 PCB route)* | — | Standard `Ø1.6–2.0 mm` PCB router | `R ≤ 0.8 mm` MX corners (dogbone or `Ø0.8 mm` micro-mill) |

#### Detailed `S1` 6061-T6 Alu Shell (`OWO-S1-SHL-001`) Machining Plan

1. **Setup 1 — Bottom Interior Cavity (`-Z` Spindle, Vise w/ Soft Jaws on Raw `82 × 62 × 51 mm` Billet):**
   - Face bottom mating plane **`Datum A` (`Z = 6.70 mm`, flatness `0.03 mm`)** and mill `0.60 mm` perimeter rabbet step (`0.80 mm` deep locating lip for Diffuser Rim).
   - Rough & finish single open cavity (`73.0 × 53.0 mm`, `2.50 mm` walls) using `Ø8.0 mm` rougher + `Ø4.0 mm` long-reach finisher (`R = 2.0 mm` vertical wall fillets — strictly `≥ 1.5 mm`!).
   - Machine stepped/sloped underside ceiling beneath the `35.0°` ramp with a `Ø6.0 mm` ball endmill leaving `≥ 3.20 mm` normal aluminum wall thickness for Setup 2's AMOLED pocket (lowest backing point `Z = 20.56 mm`).
   - Drill & rigid-tap **`4×` blind `M2.5×0.45-6H` bosses** (`X = ±30.5, Y = 10.0 / 50.0 mm`, `Ø2.05 × 8.5 mm` drill, `↧6.5 mm` thread depth; `Ø5.6 mm` boss OD).
   - Mill **`2×` vertical drop-in captive magnet/shunt pockets** (`X = ±16.5 mm`, `Y = +1.45..+5.60 mm`, ceiling `Z = 17.85 mm`) straight from `-Z` leaving `T_MAG_WALL = 0.45 mm` front skin.
2. **Setup 2 — Top Crown & `35.0°` Indexed Display Ramp (Bolt-Down Fixture Plate using `4× M2.5` Bosses → Zero Jaw Distortion!):**
   - **Op 2A (`0°` Horizontal):** Finish exterior contour (`78.0 × 58.0 mm`, `R1.8` corners), face smooth flat top crown (`19.44 mm` depth, `Z = 47.00 mm`), and mill `0.50 mm × 45°` top hairline chamfer.
   - **Op 2B (`35.0°` Sine-Plate / Indexed Fixture on same bolt-down plate):** Face continuous unbroken `35.0°` display ramp (`Ra ≤ 0.8 µm` pre-blast). Mill **two-tier stepped AMOLED pocket** (see Section 3.3 Path B — or single-tier Path A): outer cover-glass ledge (`±0.03 mm` depth, **`R = 0.80 mm` corner reliefs** with `Ø1.6 mm` endmill so square `R0.2` cover glass drops cleanly with zero corner interference), inner AMOLED cradle, and **`18.5 × 4.8 mm` (`R1.5` corners) static FPC through-slot** into the main cavity. Finish `0.50 mm` ramp-edge chamfers.
3. **Setup 3 — Front/Rear I/O & `±X` Flank Ribs (4th-Axis Indexed Tombstone OR 4 Simple Soft-Jaw Flips):**
   - **Op 3A (Rear `+Y` Wall):** Mill `2×` recessed stadium USB-C cutouts (`9.60 × 3.80 mm`, `R1.90` ends, `X = ±14.0 mm, Z = 10.50 mm`) using `Ø3.0 mm` endmill + `0.30 mm` chamfer. Zero other holes on rear wall!
   - **Op 3B (Front `-Y` Dock Wall):** Mill **`1.00 mm` deep recessed alignment step** (`73.00 × 9.80 mm`, `Z = 9.50–19.30 mm`, `R1.50` corners) + centered pogo through-window (`14.60 × 4.60 mm`, `R1.50` corners, `Z = 14.80 mm`). Leave `0.45 mm` captive magnet zones completely untouched!
   - **Op 3C/3D (`-X` and `+X` Flanks):** Mill **`6×` horizontal CNC flank ribs per side** (`Z = 13.5, 18.8, 23.8, 28.8, 33.8, 38.8 mm`; groove height `1.65 mm`, depth `1.15 mm`, stadium ends `R = 0.825 mm`) using a standard `Ø1.5 mm` carbide endmill (`L/D = 0.77`, zero chatter; `2.50 − 1.15 = 1.35 mm` solid wall remaining behind grooves!) + `0.15 mm` chamfer pass.

#### Detailed `OwO Pad` 6061-T6 Alu Shell (`OWO-PAD-SHL-001`) Machining Plan (3 Setups Total)

1. **Setup 1 (Bottom `-Z`):** Face `Datum A` (`Z = 6.70 mm`), diffuser rabbet, open cavity (`74.0 × 36.0 mm`, `R = 2.0 mm` vertical corners, ceiling `Z = 17.80 mm`), `4×` blind `M2.0×0.4-6H` bosses (`X = ±33.0, Y = -33.2/-13.0 mm`), and `2×` vertical drop-in captive magnet pockets (`X = ±16.5 mm`, `T_MAG_WALL = 0.45 mm`, ceiling `Z = 17.85 mm`).
2. **Setup 2 (Top `+Z`, Bolt-Down Fixture via `4× M2.0` Bosses):** Finish outer profile (`78.0 × 40.0 mm`, `R1.8`), smooth flat top deck (`Z = 20.00 mm`), **`58.50 × 19.00 mm` key well through-pocket** (`Y_keys = -22.50 mm`, `R = 1.50 mm` corners, clears `3×` `18.1 mm` XDA keycaps on `19.05 mm` pitch by `+0.80 mm` per side!), and `0.50 mm` top/key-well chamfers.
3. **Setup 3 (Rear `+Y` Dock Face):** Mill **`0.80 mm` protruding male alignment tongue** (`72.70 × 9.50 mm`, `Z = 9.65–19.15 mm`, `R1.20` corners, `0.40 mm × 45°` perimeter lead-in chamfer), `Mill-Max 399` target window (`11.60 × 4.00 mm`, `R1.20` corners, `X = 0, Z = 14.80 mm`), and standalone rear USB-C stadium cutout (`9.60 × 3.60 mm`, `R1.80` ends, `X = -26.0 mm, Z = 10.00 mm`).

### 2.3 Anodize Buildup, Racking-Mark Concealment & Surface Finish Rules

| Material / Part | Exact PCBWay Finish Callout | Dimensional Shift / Allowance | Masking & Cosmetic Rules |
|---|---|---|---|
| **Alu Shells (`S1` & `Pad`)** | **Glass Bead Blast `#120`–`#150` + Type II Sulphuric Matte Black Anodize** | Total oxide `12–18 µm` (`~50%` buildup = `+0.006–0.010 mm/face`); budget **`±0.015 mm` per surface** (`±0.030 mm` on external widths / internal slots) | **RACKING POINTS (MANDATORY):** Rack **EXCLUSIVELY inside blind internal `M2.5` (Terminal) / `M2.0` (Pad) tapped bosses** using titanium spring clips. Zero racking on flanks, ramp, crown, or dock face. **Mask/plug tapped holes OR chase with metric Go/No-Go gauge post-anodize.** Mark all exterior faces `CLASS-A COSMETIC`. |
| **Brass Bases (`S1` & `Pad`)** | **`C36000` Free-Machining Brass, `#120` Glass Bead Blast + Matte Clear Anti-Tarnish Lacquer** *(or Clear PVD)* | Lacquer adds `5–10 µm` (`±0.010 mm` per face) | Mask internal `4×` PCB mounting standoff tops (`Ø5.2` / `Ø4.2 mm`) if chassis-to-PCB GND contact is desired; hide all `4×` CSK base screw heads strictly inside the recessed silicone foot pocket. |
| **Diffuser Rims (`S1` & `Pad`)** | **CNC Machined Smoky-Grey Translucent Polycarbonate (`~35–45%` T), Fine-Frosted Matte (`#220` bead blast / fine matte tumble)** | Machined **`±0.08 mm` XY slip fit** into `0.60 mm` rabbet (`0.15 mm` radial expansion gap); **`2.20 ± 0.05 mm` Z height** | **ANTI-HOTSPOT RULE (6× `SK6812MINI-E`):** **DO NOT gloss vapor-polish exterior faces!** Glossy clear/smoky PC exposes 6 bright point LED hotspots. Specify fine step-over CNC (`0.05 mm` scallop) + light matte `#220`–`#320` frost (or light vapor-smooth followed by `#220` matte frost) to scatter light isotropically into one continuous laser-level neon bar. |

> **PC-to-Aluminum Thermal Expansion Check:** `CTE_PC (65 µm/m·°C) − CTE_Al (23 µm/m·°C) = 42 µm/m·°C`. Over `76.8 mm` width across `ΔT = 35°C` (`10°C → 45°C`), differential growth is `0.113 mm` (`0.056 mm/side`). Designing a **`0.15 mm/side` radial slip clearance** between the Diffuser Rim's inner step and the Aluminum Shell's locating lip guarantees zero binding or stress crazing.

---

## 3. Critical 1D/2D Tolerance Stackups (Zero-Bind Guarantee)

All RSS calculations assume standard CNC `3σ` Gaussian process capability (`Cpk ≥ 1.33`): `T_RSS = √(Σ t_i²)`.

### 3.1 Stackup 1 — Coplanar RGB Light Bar (`Z = 4.50–6.70 mm`, Terminal vs. Pad)

**Requirement:** Relative vertical step `ΔZ_bar = |Z_Terminal − Z_Pad|` across the `Y = 0.00 mm` dock seam at both `Z = 4.50 mm` (brass/diffuser seam) and `Z = 6.70 mm` (diffuser/shell seam) must remain **`≤ ±0.12 mm` RSS** (imperceptible to human eye/touch; threshold `~0.15–0.20 mm`).

#### Static Compression Check (Why Both Units Settle Equally)
- **Terminal `S1`:** `m ≈ 310 g` (`3.04 N`) on `70.0 × 50.0 mm` (`3,500 mm²`) silicone foot → **`p = 0.87 kPa`**.
- **`OwO Pad`:** `m ≈ 195 g` (`1.91 N`) on `70.0 × 32.0 mm` (`2,240 mm²`) silicone foot → **`p = 0.85 kPa`**.
- Because contact pressure is matched within `2.3%`, elastic deflection on `50A` Shore silicone (`E ≈ 2.4 MPa`) is `< 0.001 mm` on both halves — differential static sag is effectively **zero**!

#### 1D Z-Chain Table (Desk `Z = 0.00 mm` → Diffuser Top `Z = 6.70 mm`)

| # | Contributor (Per Unit) | Nominal (`mm`) | Spec Tol (`± mm`) | Process Control Requirement |
|---:|---|---:|---:|---|
| 1 | Silicone foot sheet thickness (`50A` calendered) | `1.45` | `±0.030` | Precision calendered sheet (Rogers/Saint-Gobain), matched-lot die-cut |
| 2 | `3M 467MP` PSA thickness + foot compression variance | `0.05` | `±0.020` | Controlled `50 µm` transfer adhesive, uniform roll-down |
| 3 | Brass Base underside foot pocket depth (`−`) | `−0.50` | `±0.030` | **Boxed critical CNC datum** from bottom face (`03-cnc-weighted-base/`) |
| 4 | Brass Base exterior skirt height + flatness (`Z = 1.0→4.5`) | `3.50` | `±0.030` | **Boxed critical CNC dim**; flatness `0.025 mm` across `78 mm` |
| 5 | Smoky PC Diffuser Rim Z-height (`Z = 4.5→6.7`) | `2.20` | `±0.040` | **Boxed critical CNC dim** (tightened from ISO 2768-c!) |
| — | **Single-Unit Total (`Z = 4.50 mm` seam, Items 1–4)** | **`4.50`** | **RSS `±0.056`** | Worst-case linear `±0.110 mm` |
| — | **Single-Unit Total (`Z = 6.70 mm` seam, Items 1–5)** | **`6.70`** | **RSS `±0.069`** | Worst-case linear `±0.150 mm` |

#### Relative Step Across Dock Seam (`ΔZ = Z_Terminal − Z_Pad`, `×√2` for RSS, `×2` for WC)

| Seam Datum | Nominal Step | Relative RSS (`3σ`) | Relative Worst-Case (Unmatched) | Relative Worst-Case (Same-Sheet Silicone) | Verdict |
|---|---:|---:|---:|---:|---|
| **Bottom Light-Bar Edge (`Z = 4.50 mm`)** | `0.00 mm` | **`±0.079 mm`** | `±0.220 mm` | `±0.175 mm` | **PASS (`≤ ±0.12 mm` RSS)** |
| **Top Light-Bar Edge (`Z = 6.70 mm`)** | `0.00 mm` | **`±0.097 mm`** | `±0.300 mm` | `±0.255 mm` | **PASS (`≤ ±0.12 mm` RSS, 19% margin)** |

> **Fallback Sensitivity Check:** Even if PCBWay holds Diffuser Rim Z-height at `±0.05 mm` and standard silicone at `±0.05 mm`, relative top-edge RSS is `√2 × √(0.05²+0.02²+0.03²+0.03²+0.05²) = ±0.120 mm` — still right on the `≤ ±0.12 mm` target! Keeping calendered `±0.03 mm` silicone and `±0.04 mm` PC thickness gives a robust **`±0.097 mm` RSS** production margin.

---

### 3.2 Stackup 2 — Magnetic Pogo Dock (`Z = 14.80 mm`, `X = 0` & `±16.50 mm`)

#### Verified Mill-Max Datasheet Mechanical Limits
- **Terminal Spring Header (`Mill-Max 829-22-004-20-001101`):** `2.54 mm` pitch, max stroke **`1.397 mm`** (`0.055"`), recommended mid-stroke **`0.699 mm`** (`0.0275"`), safe working band **`[0.25, 1.15 mm]`**, plunger tip **`Ø0.81 mm`**, spring force `~25 gf` initial / **`~60 gf` (`0.59 N`) at mid-stroke** (`2.35 N` total for 4 pins).
- **Pad Target Strip (`Mill-Max 399-10-104-10-008000`, `#1940` flat pin):** `2.54 mm` pitch, flat gold target face **`Ø1.829 mm`** (`0.072"`).
- **CRITICAL EE/ME INTEGRATION CATCH (`Z_POGO = 14.80 mm` vs. Standard `2.54 mm` R/A Centerline):** Right-angle `829-22-004-20-001101` puts its pin centerline `2.54 mm` above its mounting PCB (`8.90 + 2.54 = 11.44 mm` on Terminal; `8.40 + 2.54 = 10.94 mm` on Pad). To lock `Z_POGO = 14.80 mm` coplanar with the `Ø6×3 mm` magnets (zero pitching torque!):
  - **Primary (`ADR-0010`):** Mount `829` & `399` onto tiny `14 × 7 × 1.6 mm` **castellated FR-4 vertical riser adapters** (or vertical-mount `829-22-004-10-001101` on a tiny right-angle daughterboard) soldered directly to the main PCB (`±0.10 mm` Z repeatability, zero hand-formed pins).
  - **Optional Cost-Down Trade for ME/EE Review:** Shifting global parameter `Z_POGO` from `14.80 mm` → `11.44 mm` (and raising Pad PCB `+0.50 mm` to `Z_top = 8.90 mm`) allows 100% direct-soldered right-angle `829` & `399` with zero risers (`−$1.50/pair`), while keeping `2.74 mm` solid aluminum below the pogo window above the `Z = 6.70 mm` Diffuser Rim. Because `Z_POGO` is a master skeleton parameter, this is a 1-number test in Milestone 2!

#### A. Axial Y Pogo Compression Stackup (Datum `Y = 0.00 mm` Flush Outer Bezels)

**Protected-Tip Geometry:** Terminal's female alignment recess floor is at `Y = +1.00 mm`; Pad's `0.80 mm` male tongue terminates at `Y = +0.80 mm` (leaving `0.20 mm` axial bottoming relief so the outer `78.0 mm` matte-black bezels always close flush at `Y = 0.00 mm`). Pad's `Mill-Max 399` flat targets sit recessed `0.05 mm` inside the tongue tip (`Y = +0.75 mm`). Terminal's `Mill-Max 829` uncompressed plunger tips sit at **`Y = +0.05 mm`** — **physically recessed `0.05 mm` behind Terminal's outer front aluminum bezel** when undocked (zero snagging!), and compressed **`0.75 − 0.05 = 0.70 mm`** (exact `0.699 mm` mid-stroke!) when snapped flush!

| # | Contributor (Axial Y Loop) | Nominal (`mm`) | Tol (`± mm`) | Notes |
|---:|---|---:|---:|---|
| 1 | Terminal Shell `Datum B` (`Y = 0`) → `M2.5` locating boss | `10.00` | `±0.050` | CNC Setup 1 + Setup 3B datum tie |
| 2 | Terminal PCB locating hole → pogo riser pad (`Y`) | `−3.80` | `±0.080` | Single tight `Ø2.55 mm` locating boss |
| 3 | `Mill-Max 829` body + solder placement length | `−6.15` | `±0.130` | Mill-Max `±0.005"` length spec |
| 4 | Pad Shell `Datum B` (`Y = 0`) → `M2.0` locating boss | `−13.00` | `±0.050` | CNC Setup 1 + Setup 3 datum tie |
| 5 | Pad PCB locating hole → target riser pad (`Y`) | `+9.40` | `±0.080` | Single tight `Ø2.05 mm` locating boss |
| 6 | `Mill-Max 399` target standoff + solder placement | `+4.35` | `±0.100` | Mill-Max `±0.004"` spec |
| 7 | Type II anodize buildup on both `Y = 0` mating faces (`2×`) | `0.00` | `±0.030` | `±0.015 mm` per mating face |
| — | **Net Pogo Compression** | **`0.700`** | **RSS `±0.214`** | **WC Linear `±0.520 mm`** |

- **`3σ` RSS Operating Compression:** **`[0.486 mm, 0.914 mm]`** — strictly inside Mill-Max's `[0.25, 1.15 mm]` golden zone (**`>0.23 mm` margin on both ends!**).
- **100% Worst-Case Linear Compression:** **`[0.180 mm, 1.220 mm]`** — strictly `> 0.00 mm` (no open circuit) AND `< 1.397 mm` max stroke (**zero hard bottom-out even at 100% worst-case!**).

#### B. Radial X/Z Alignment Step (Zero-Bind) & Target Pad Hit Proof

| Feature | Terminal Female Recess (`mm`) | Pad Male Tongue (`mm`) | Min Clearance (MMC + Max Anodize) | Max Slop (LMC) | Verdict |
|---|---|---|---|---|---|
| **Width (`X`)** | `73.00 +0.08 / −0.00` | `72.70 +0.00 / −0.08` | **`+0.24 mm` total (`+0.12/side`)** | `0.46 mm` (`±0.23`) | **ZERO BIND** |
| **Height (`Z`)** | `9.80 +0.08 / −0.00` | `9.50 +0.00 / −0.08` | **`+0.24 mm` total (`+0.12/side`)** | `0.46 mm` (`±0.23`) | **ZERO BIND** |
| **Axial Depth (`Y`)** | `1.00 +0.05 / −0.00` | `0.80 +0.00 / −0.05` | **`+0.17 mm` relief gap** | `0.30 mm` | **BEZELS ALWAYS FLUSH** |
| **Corner Radii** | `R1.50` internal | `R1.20` external + `0.40×45°` lead-in | Self-guiding chamfered entry | — | **ZERO CORNER HIT** |

- **Plunger-to-Target Radial Eccentricity Check:** Allowable radial offset for `Ø0.81 mm` plunger crown staying 100% inside `Ø1.829 mm` flat `#1940` target face = **`±0.510 mm`**.
- **Actual Radial RSS (`X` or `Z`):** `√(0.15² [step] + 0.10² [Term PCB/riser] + 0.10² [Pad PCB/riser] + 0.05² [Term CNC] + 0.05² [Pad CNC]) =` **`±0.218 mm`** (**`2.34×` radial safety factor!**).

#### C. Captive `0.45 mm` Magnet Air Gap & Pull-Force Margin

- **Nominal Pole-to-Pole Air Gap:** `0.45 mm` (Term skin) `+ 0.20 mm` (axial relief) `+ 0.45 mm` (Pad skin) = **`1.10 mm`**.
- **Gap Tolerance:** RSS `√(0.05² + 0.05² + 0.05² + 0.05² + 0.03²) = ±0.104 mm` → `3σ` gap **`[1.00, 1.20 mm]`** (WC max `1.33 mm`).
- **Force Balance:** `2×` pairs of `Ø6.0 × 3.0 mm` N52 discs backed by `1.0 mm` SPCC closed-loop horseshoe plates deliver **`~14.2–16.5 N` (`1.45–1.68 kgf`)** at `1.10–1.20 mm` gap vs. **`2.35 N` (`0.24 kgf`)** total 4-pin `Mill-Max 829` spring push-back → **`≥ 6.0×` clamping safety factor** (decisive snap, zero bounce!).

---

### 3.3 Stackup 3 — `35.0°` AMOLED Flush Pocket (`±0.10 mm` Flushness Target)

> **Critical ME Design Review Finding:** Bare `BOE B024JMV-N50-6DP0` thickness is **`0.90 ± 0.10 mm`**. Combining it directly in series with `3M VHB` (`0.25 ± 0.025 mm`) + `0.50–0.70 mm` optical cover glass yields **`1.65–1.85 mm`** total stack — **not** the `0.65 mm` single-cut depth cited in conceptual renders. Below are the two valid 3-axis production pocket architectures (both machined in the exact same Setup 2B `35.0°` pass, leaving **`+8.4 mm`** vertical clearance above the motherboard!).

#### Comparison: Path A (Single-Tier Direct Stack) vs. Path B (Recommended Two-Tier Stepped Pocket)

| Parameter | Path A — Single-Tier (`ADR-0010` `52.16×39.32`) | **Path B — Two-Tier Stepped Pocket (ME Recommended)** |
|---|---|---|
| **Outer Pocket Opening** | `52.16 × 39.32 mm` (`4.18 mm` top/bot margins) | **`54.16 × 41.32 mm`** (`3.18 mm` top/bot margins, `11.92 mm` cheeks) |
| **Cover Glass Size & Thick.** | `51.56 × 38.72 × 0.50 ± 0.03 mm` (OCA bonded) | **`53.56 × 40.72 × 0.55 ± 0.03 mm`** (black silkscreen border hides perimeter gap!) |
| **Outer Ledge Depth (`N`)** | `1.78 ± 0.03 mm` (single floor) | **`0.83 ± 0.03 mm`** (`1.0 mm` perimeter VHB shelf) |
| **Inner AMOLED Cradle Depth** | *(same floor as above)* | **`2.10 ± 0.05 mm`** (`51.96 × 39.12 mm` cradle + `0.45 mm` compressible Poron) |
| **Ramp Wall Remaining** | `3.20 − 1.78 = 1.42 mm` solid alu floor | `3.20 − 2.10 = 1.10 mm` solid alu floor (`3.50 mm` wall → `1.40 mm` floor) |
| **BOE `±0.10 mm` Coupling** | **Coupled** directly into glass flushness | **100% Decoupled!** Poron foam absorbs `±0.10 mm` panel variance w/ zero glass stress |

#### 1D Normal Flushness Math (`N = 0.00 mm` at `35.0°` Anodized Ramp; Negative = Safely Recessed)

| Contributor | Path A Nom / Tol (`mm`) | **Path B (Recommended) Nom / Tol (`mm`)** |
|---|---:|---:|
| CNC Pocket / Ledge Depth (`−`) | `−1.78 ± 0.030` | **`−0.83 ± 0.030`** |
| `3M 4905/5915` Perimeter VHB (`+`) | `+0.25 ± 0.025` | **`+0.25 ± 0.025`** |
| Bare AMOLED `B024JMV-N50-6DP0` (`+`) | `+0.90 ± 0.100` | *(Decoupled on `0.45 mm` Poron — `0.00`)* |
| Optical OCA Layer (`+`) | `+0.10 ± 0.015` | *(Optional air-gap or OCA — `0.00`)* |
| Optical Cover Glass (`+`) | `+0.50 ± 0.030` | **`+0.55 ± 0.030`** *(locked Option A per `#135`; do NOT sub `0.70 mm` on `0.83 mm` ledge)* |
| Type II Anodize Differential (`±`) | `0.00 ± 0.015` | **`0.00 ± 0.015`** |
| **Nominal Step vs. `35.0°` Ramp** | **`−0.030 mm`** *(micro-recessed)* | **`−0.030 mm`** *(micro-recessed; protects glass edge!)* |
| **`3σ` RSS Flushness** | `±0.112 mm` *(marginal vs `±0.10`)* | **`±0.052 mm`** (**`1.9×` inside `±0.10 mm` target!**) |
| **Worst-Case Linear Range** | `[−0.245, +0.185 mm]` | **`[−0.130 mm recessed, +0.070 mm proud]`** |
| **Tier-2 Rear Gap (Note 7 `> 0.30 mm`)** | *(n/a)* | **`0.620 mm` nom / `0.415 mm` WC** (`1.00 mm` max body; **`7.8%` Poron compression `≤ 35%`**; `0.315 mm` / `30.0%` at `1.10 mm` folded FPC) |

**Recommendation for ME Sign-Off:** Adopt **Path B (Two-Tier Stepped Pocket)** in `OWO-S1-SHL-001`. It cuts flushness scatter in half (**`±0.052 mm` RSS**), adds zero CNC setups, eliminates rigid-glass bending stress via the `0.45 mm` Poron backing pad, and uses a `1.0 mm` black printed cover-glass border to conceal the `0.30 mm` assembly clearance gap cleanly.

---

### 3.4 2D Engineering Drawing (`.pdf`) Callout Checklist for PCBWay

Generate one automated vector 2D PDF per CNC part using **`build123d` orthographic SVG projections + `cairosvg`** (optionally inspected in FreeCAD) into its corresponding `hardware/releases/<rev>/pcbway/` folder. Every drawing must carry: **Part Number, Rev, Material Grade, Surface Finish, Third-Angle Projection, Units (`mm`), General Tolerance (`ISO 2768-m` metals / `ISO 2768-c` PC), and explicit boxed critical callouts below.**

#### Folder `02-cnc-aluminum-shell/` (`OWO-S1-SHL-001.pdf` & `OWO-PAD-SHL-001.pdf`)
- [ ] **Datums:** `Datum A` = Bottom mating plane (`Z = 6.70 mm`, flatness **`0.03 mm`**); `Datum B` = Dock wall (`Y = 0.00 mm`, perpendicularity `0.05 mm | A`); `Datum C` = `X = 0.00 mm` symmetry centerplane.
- [ ] **Boxed Critical Tolerances (`S1`):**
  - `35.0° ± 0.1°` ramp angle relative to `Datum A`.
  - Stepped AMOLED outer glass pocket: width/height **`±0.05 mm`**, ledge depth **`0.83 ± 0.03 mm`**, corner reliefs **`R0.80 ± 0.05 mm`**.
  - Front alignment recess: `73.00 +0.08/−0.00 × 9.80 +0.08/−0.00 × 1.00 +0.05/−0.00 mm`, true position `⌖ 0.06 | A | B | C`.
  - Captive magnet skin thickness: **`0.45 ± 0.05 mm`** (`X = ±16.50 ± 0.05 mm`).
  - Rear dual USB-C cutouts (`X = ±14.00 ± 0.08 mm`, `Z = 10.50 ± 0.08 mm`).
- [ ] **Boxed Critical Tolerances (`OwO Pad`):**
  - Rear male alignment tongue: `72.70 +0.00/−0.08 × 9.50 +0.00/−0.08 × 0.80 +0.00/−0.05 mm`, `0.40 × 45°` lead-in chamfer.
  - Captive magnet skin thickness: **`0.45 ± 0.05 mm`** (`X = ±16.50 ± 0.05 mm`).
  - Key well opening: `58.50 ± 0.08 × 19.00 ± 0.08 mm`, `R1.50` corners; standalone USB-C at `X = -26.00 ± 0.08, Z = 10.00 ± 0.08 mm`.
- [ ] **Thread Callouts:**
  - `S1`: `4× M2.5×0.45-6H ↧6.5 / Ø2.05 ↧8.5` (one locating shoulder `Ø2.55 +0.00/−0.03` or stepped boss alignment note).
  - `Pad`: `4× M2.0×0.4-6H ↧5.0 / Ø1.60 ↧7.0`.
  - Explicit note: **"Mask/plug all tapped holes prior to anodizing OR chase post-anodize to pass metric 6H Go/No-Go gauge."**
- [ ] **Cosmetic & Anodize Rack Note:** Cross-hatch all exterior faces `CLASS-A COSMETIC: #120 GLASS BEAD BLAST + TYPE II MATTE BLACK ANODIZE. ZERO TOOL MARKS.` Call out **`RACK EXCLUSIVELY INSIDE INTERNAL BLIND THREADED BOSSES`**.
- [ ] **Explicit Exclusion Note:** *"Per `ADR-0011`: NO DIY sealed acoustic chamber, NO shell O-ring groove (factory-sealed rear `Same Sky CES-693118-34L200` seats via `1.0 mm` Poron/EPDM gasket behind the rear micro-dot grille)."*

#### Folder `03-cnc-weighted-base/` (`OWO-S1-BAS-001.pdf` & `OWO-PAD-BAS-001.pdf`)
- [ ] **Datums:** `Datum A` = Top diffuser-seating ledge (`Z = 4.50 mm`, flatness **`0.025 mm`**); `Datum B` = Dock edge (`Y = 0.00 mm`).
- [ ] **Boxed Critical Tolerances (BOTH Bases):**
  - Exterior skirt thickness (`Z = 1.00→4.50 mm`): **`3.50 ± 0.03 mm`**, parallelism `0.025 mm | A`.
  - Underside silicone foot pocket depth: **`0.50 ± 0.03 mm`** (datum from bottom skirt plane).
  - Integral PCB standoff height: `S1` **`2.80 ± 0.05 mm`** above `Datum A` (`Z = 7.30 mm`); `Pad` **`2.30 ± 0.05 mm`** above `Datum A` (`Z = 6.80 mm`), with 1 precision locating boss shoulder (`Ø2.50` / `Ø2.00 h7`).
  - `4×` `90°` countersinks (`M2.5` Terminal / `M2.0` Pad) strictly recessed below the silicone foot pocket floor (`≥ 0.30 mm` head sub-flush).
- [ ] **Finish Callout:** `C36000 Brass — #120 Glass Bead Blast + Matte Clear Anti-Tarnish Lacquer. Mask internal PCB standoff tops if GND bonded.`

#### Folder `04-diffuser-rim/` (`OWO-S1-DIF-001.pdf` & `OWO-PAD-DIF-001.pdf`)
- [ ] **Boxed Critical Tolerances (BOTH Rims):**
  - Vertical light-bar height: **`2.20 ± 0.04 mm`** (tightened from ISO 2768-c — critical for coplanar light-bar alignment!), parallelism `0.03 mm`.
  - Exterior perimeter (`76.80 × 56.80` / `76.80 × 38.80 mm`): **`±0.08 mm`**; internal locating step slip-fit **`±0.08 mm`**.
- [ ] **Material & Diffusion Callout:** `Smoky-Grey Translucent Polycarbonate (~35–45% T). Fine CNC finish + #220 Matte Bead Frost on outer vertical walls to eliminate LED hotspots. DO NOT gloss vapor-polish exterior faces.`

#### Folder `05-mjf-prototype/` (`OWO-S1-SHL-MJF.3mf` & `OWO-PAD-SHL-MJF.3mf`)
- [ ] Export binary `.3mf` (preferred, embeds `mm`) + `.stl` fallback with mesh chord deviation **`≤ 0.01 mm`**.
- [ ] Apply **`CLR_MJF_DELTA = +0.18 mm`** mating clearance to: front dock alignment step/tongue, diffuser rabbet, AMOLED pocket, USB-C cutouts, and captive magnet slots (MJF `HP PA12` accuracy is `±0.2%` / `±0.3 mm` floor).
- [ ] Resize `4×` Terminal bosses to **`Ø3.50 × 6.5 mm`** (`M2.5` short brass heat-set inserts, McMaster `94180A321`) and `4×` Pad bosses to **`Ø3.20 × 5.0 mm`** (`M2.0` short brass heat-set inserts, McMaster `94180A312`) — never print direct `M2`/`M2.5` threads in PA12!
- [ ] Finish callout: **`HP Multi Jet Fusion PA12 — Dyed Black`** (vapor smoothing NOT required — speakerless v1 needs no airtight seal!).

---

## 4. `build123d` MCAD Sub-Ticket Execution Sequence (`#8` & `#11`)

Broken into **6 reviewable milestones** so your ME friend can inspect open `.step` models (in FreeCAD, SolidWorks, or any CAD viewer) and automated 2D PDFs at crisp sign-off gates before any metal is cut.

| Milestone | Linked Issue(s) | Owner / Deliverable | Concrete Exit Gate & ME Friend Review Checklist |
|---|---|---|---|
| **M0 — Parametric Spec & ECAD Outlines** | `#8`, `#11`, `#7` | `terminal_mcad_spec.py` / `pad_mcad_spec.py` + KiCad `Edge.Cuts` (`70×48` & `72×34.5 mm`) | Verify all Section 1.4 parameters regenerate cleanly under `uv run --directory hardware pytest` with `ADR-0011` + `ADR-0012` locks (`Z_pogo = 10.17 mm` contact centerline / `11.44 mm` insulator top, AMOLED Path B two-tier pocket). |
| **M1 — Terminal `V3` 3-Part CNC Solid Models** | `#8` | `OWO-V3-SHL-001.step`, `OWO-V3-BAS-001.step`, `OWO-V3-DIF-001.step`, `OWO-V3-MAG-001.step` | Automated `build123d` unit tests + FreeCAD section cuts prove **zero internal undercuts** along `-Z`, `35°`, `±Y`, `±X`. Verify `≥ 1.35 mm` solid wall behind `6×` flank ribs, `0.50 mm` captive magnet skin, and `R ≥ 2.0 mm` cavity fillets. |
| **M2 — `OwO Pad` 4-Part Solid Models & Switch Stack** | `#11` | `OWO-PAD-SHL-001.step`, `OWO-PAD-BAS-001.step`, `OWO-PAD-DIF-001.step`, `OWO-PAD-MAG-001.step`, `OWO-PAD-PLT-001.step` | Verify `59.0 × 19.6 mm` key well clears XDA PBT keycaps through full switch travel (`≥ 0.70 mm` clearance), rear-cleared FR-4 plate clears `USB4105`/`RP2040`/`Mill-Max 399`, and coplanar `Z = 4.5–6.7 mm` step = `0.00 mm`. |
| **M3 — Full Top-Level Assembly & ECAD Clash Audit** | `#8`, `#11`, `#7` | Docked `.step` assembly (w/ `kicad-cli` exported 3D PCBAs + COTS) | OpenCASCADE `build123d` solid-volume intersection + Blender 5.2.1 LTS BVH sweep (`cad_import_bridge.py`) return **0 solid collisions** across Terminal + Pad docked pair. Confirm PCB clearance, `0.70 mm` nominal pogo compression, `FPC` bend radius `≥ 1.5 mm`, and `ESP32` RF window keepout. |
| **M4 — MJF PA12 Fit-Check Prototype Build** | `#8`, `#11` | `05-mjf-prototype/` (`.3mf` shells + laser steel keepers + SLA smoky PC rims) | Order `2×` MJF PA12 shells (`~$18` pair) + off-the-shelf `BOE` panel + `N52` magnets + 5-pin `Mill-Max 829/399`. Bench-validate: (1) magnetic snap feel (`~1.5 kgf`), (2) `POGO_DOCK_ID` resistive ADC detection (`1.35–1.95 V`), (3) `FH35C` FPC fold length, (4) coplanar light-bar diffusion with `SK6812MINI-E`. |
| **M5 — Production CNC Release Pack & 2D PDFs** | `#8`, `#11` | `hardware/releases/v1.0/pcbway/` (`02`, `03`, `04` `.step` + `cairosvg` `.pdf` + quote manifest) | ME friend redlines & signs off all **6 CNC 2D PDFs** against Section 3.4 checklist (boxed critical dims, `M2.5`/`M2.0` thread chase notes, internal boss rack points, matte-frosted PC callout). Run `validate_pcbway_package.py` (`GREEN`), PCBWay DFM quote, and release qty 5–10 aluminum/brass pilot batch! |
