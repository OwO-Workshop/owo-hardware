# 08 — Blender ↔ `build123d` / KiCad 10 Golden-Master Verification Bridge & Pre-Mfg Gate

Practical handoff contract and pre-manufacturing visual/collision gate bridging our locked `ADR-0011` / `ADR-0012` **OwO Terminal S1-Audio (`V3`)** (`78.0 × 67.0 × 50.0 mm`) + **`2×1` OwO Pad** (`78.0 × 40.0 × 20.0 mm`) Blender prototypes to programmatic **`build123d` (OpenCASCADE `OCP`) + KiCad 10 (`kicad-cli`)** CAD/ECAD per [`ADR-0014`](../adr/0014-foss-build123d-kicad-blender-hardware-toolchain.md) and back through a headless **Blender 5.2.1 LTS (Cycles Metal GPU)** QC gate (`cad_import_bridge.py`) before paying PCBWay.

---

## 1. Clear Boundary Rule — Authority Handover

```text
PHASE A (COMPLETE)                  PHASE B (NEW MASTER — ADR-0014)      PHASE C (READ-ONLY GATE)
Blender Python Mockups  ──datums──► build123d (.py) + KiCad 10 (.kicad_*) ──.step──► Blender 5.2.1 LTS QC Rig
(build_render.py,                   • Single geometric & ECAD truth                   • ZERO geometry edits
 build_blowout.py)                  • Drives PCBWay CNC/PCBA quotes                   • BVH collision + macro QC
 • Frozen as visual ref             • Owns all tolerances & DFM                       • 4K hero & 360° renders
```

**Hard Rule (Non-Negotiable):**
1. **Handover Instant:** The moment `build123d` parametric MCAD (`hardware/mcad/`) and KiCad 10 ECAD (`hardware/ecad/`) are generated from the canonical datum contract, **`build123d` + KiCad 10 become the sole geometric and electrical masters**. Blender permanently stops authoring manufacturing geometry.
2. **Read-Only QC Consumer:** From that point onward, Blender `5.2.1 LTS` ONLY ingests frozen `build123d` and `kicad-cli` exports (`.step` → `.glb`, `.obj`, `.usd`, `.stl`) via `cad_import_bridge.py` to run automated BVH collision checks, datum-drift assertions, macro clearance inspections, and 4K launch renders.
3. **Never Patch in Blender:** If the Blender QC gate catches a seam step, USB-C plug clash, pogo misalignment, or PCB interference, **never adjust vertices/transforms in Blender**. Fix the parametric feature in `build123d` (or footprint/placement in KiCad 10) → re-export `.step` → re-run the headless gate until `PASS`.
4. **Coordinate Frame Lock:** `build123d`, `KiCad 10`, Blender `5.2.1 LTS`, and PCBWay 3-axis CNC all share the exact right-handed **`Z-up`** frame (`1.000 mm` in `build123d`/`KiCad` = `0.001 m` in Blender; zero `90°` X-axis flip on round-trip).

---

## 2. Single-Source-of-Truth Datum Handoff (Blender Reference → `build123d` / KiCad 10)

Extracted directly from `hardware/slim-wedges/s01-pure-02-slim/build_render.py` and `hardware/blowout/s01-final/build_blowout.py` and reconciled against `docs/adr/0010-speakerless-s1-pure-02-slim-wedge.md`.

### 2.1 Global Origin & Combined Docked Envelope

| Datum | Canonical Value (mm) | Meaning |
|---|---:|---|
| **Origin `(0, 0, 0)`** | `(0.00, 0.00, 0.00)` | Center-bottom of the vertical magnetic dock seam on the desk plane (`Z = 0.00`) |
| **X Axis** | `[-39.00, +39.00]` (`78.00 W`) | `-X` = Left (Host USB-C, ESP32 antenna, Pad USB-C, Cyan RGB); `+X` = Right (Hub Port 1, Amber RGB) |
| **Y Axis (Terminal S1)** | `[0.00, +58.00]` (`CY = +29.00`) | `Y = 0.00` front dock wall → `Y = +58.00` unbroken rear wall |
| **Y Axis (OwO Pad)** | `[-40.00, 0.00]` (`CY = -20.00`) | `Y = -40.00` front face → `Y = 0.00` rear dock mating wall |
| **Combined Docked Envelope** | `78.00 × 98.00 × 47.00` | Under 10 cm deep; `0.00 mm` exterior width/plinth step at `Y = 0.00` |

### 2.2 Master Feature Table (`X / Y / Z` in mm)

| Subsystem / Feature | Exact Canonical Datums (mm) | Source / Reconciliation Note |
|---|---|---|
| **Coplanar Desk Gap & Silicone Foot** | `Z = 0.00 → 1.00` exposed (`1.45` pad in `0.50` underside brass recess). Term: `70.0 × 50.0` (`CY = +29.0`, pocket `70.4 × 50.4`). Pad: `70.0 × 32.0` (`CY = -20.0`, pocket `70.4 × 32.4`). Corner `R = 1.20`, bot chamfer `0.20–0.22`. | `build_blowout.py` L1235–1255, L1765–1780 |
| **Coplanar Satin-Brass Skirt (`C36000`)** | **`Z = 1.00 → 4.50`** (`3.50` tall) on **BOTH** units. Corner `R = 1.80`, bot chamfer `0.70`, top chamfer `0.42`. Term outer `78.0 × 58.0`; Pad outer `78.0 × 40.0` (inner pocket `72.4 × 34.5`, floor `Z = 3.70`). | Exact `0.00 mm` step (`±0.05 mm` CNC tol) |
| **Terminal Internal Brass Ballast** | Stepped block `68.8 × 46.8`, `Z = 4.10 → 6.20` (`CY = +29.0`, top chamfer `0.35`, corner `R = 1.20`), central relief `46.0 × 24.0` to `Z = 5.10`. Strictly inside `71.4 × 51.4` diffuser opening (`+1.30 mm`/side clear). `4× Ø5.2` standoffs to `Z = 7.30`. | `build_blowout.py` L1258–1274 |
| **Coplanar Smoky PC Diffuser Rim** | **`Z = 4.50 → 6.70`** (`2.20` tall, **`0.60 mm` perimeter inset**) on **BOTH** units. Outer `R = 1.30`, inner `R = 1.00`, top/bot chamfers `0.16`. Term: `76.8 × 56.8` outer / `71.4 × 51.4` inner (`2.70` wall). Pad: `76.8 × 38.8` outer / `71.6 × 33.6` inner (`2.60` wall). | *Reconciled:* `build_render.py` used `4.45–6.75` solely to prevent Cycles light-leak gaps; **lock CAD to exact `4.50–6.70`** + internal `0.15 mm` light-trap step. |
| **Terminal S1 CNC Shell (`6061-T6`)** | `78.0 × 58.0`, `Z = 6.70 → 47.00`. Corner `R = 1.80`, bot chamfer `0.30–0.35`, top/ramp-side `CNC_CHAMFER = 0.50` (`45°`), ramp crease chamfers `0.40`. Front vertical wall `Z = 6.70 → 20.00` (`Y = 0.00`). Unbroken **`35.0°`** ramp: `ΔZ = 27.00`, `ΔY = 38.5600` (`Y = 0.00 → 38.5600`), slope length `47.0731`. Flat top crown: `19.4400` (`Y = 38.5600 → 58.00`, `Z = 47.00`). | *Reconciled wall thickness:* `build_blowout.py` used `2.40 mm` walls (`73.2 × 53.2` bay); `ADR-0010` locks **`2.50 mm` walls (`73.0 × 53.0` bay)** so min wall behind `1.15 mm` flank ribs = **`1.35 mm`** (safer for PCBWay 6061-T6). Roof `2.50 mm` (ceiling `Z = 44.50`). |
| **`6×` Horizontal CNC Flank Ribs (`±X`)** | `X = ±39.00`, slot height `1.65`, depth `1.15`, stadium ends, edge break `0.16–0.20`, rear stop `Y = 53.00` (`5.00` rear pillar). Exact `Z` & `[Y_front, Y_back]` (`L`):<br>• Rib 0: `Z = 13.50`, `Y ∈ [5.50, 53.00]` (`L = 47.50`)<br>• Rib 1: `Z = 18.80`, `Y ∈ [5.50, 53.00]` (`L = 47.50`)<br>• Rib 2: `Z = 23.80`, `Y ∈ [11.31, 53.00]` (`L = 41.69`)<br>• Rib 3: `Z = 28.80`, `Y ∈ [18.45, 53.00]` (`L = 34.55`)<br>• Rib 4: `Z = 33.80`, `Y ∈ [25.59, 53.00]` (`L = 27.41`)<br>• Rib 5: `Z = 38.80`, `Y ∈ [32.73, 53.00]` (`L = 20.27`) | Formula (`Z > 19.2`): `Y_front = ((Z + 0.9) - 20.0) / tan(35°) + 4.6` (`4.6 mm` clear of `35°` face). Identical in both scripts. |
| **`2.41"` AMOLED (`BOE B024JMV-N50-6DP0`)** | Centered on `35.0°` ramp at `s = 23.5365`, `(X, Y, Z) = (0.00, 19.2800, 33.5000)`, rot `+35.0°` about `+X` (`n = (0, -0.573576, 0.819152)`). Cover glass `51.56 × 38.72 × 0.50` (`4.18` top/bot slope margin). Active `4:3` (`600×450`): `48.96 × 36.72` (`Y ∈ [4.24, 34.32]`, `Z ∈ [22.97, 44.03]`). CNC pocket: `52.16 × 39.32 × 0.65` (`0.30`/side reveal; `12.92` side cheeks). Bare panel `50.76 × 37.92 × 0.90`, VHB `0.15–0.30`, FPC slot `18.5 × 4.8` offset `-14.2` down-ramp from center. | `build_render.py` L94–100, L1530–1585; `build_blowout.py` L1540–1655 |
| **Front Magnetic Pogo Dock (`Y = 0.00`)** | Centerline **`Z = 14.80`**. Terminal CNC alignment step: `73.0 × 9.8 × 1.00 deep` centered `(0.0, 0.0, 14.40)` (`Z ∈ [9.50, 19.30]`). **`Mill-Max 829`** (Term) ↔ **`Mill-Max 399`** (Pad) 4-pin `2.54 mm` pitch at **`X = [-3.81, -1.27, +1.27, +3.81]`** (Term window `14.6 × 4.6`, Pad window `11.6 × 4.0`). Keyed `2× Ø6.0 × 3.0` N52 magnets at **`X = ±16.50, Z = 14.80`** (`Ø6.20–6.30` bore; Term `N`-L/`S`-R, Pad `S`-L/`N`-R). `TI DRV5032` Hall sensor at `(-16.50, +9.20, Z_pcb_top)`. | `build_blowout.py` L1396, L1420–1435, L1530–1534, L1858–1867 |
| **Rear USB-C Ports (`GCT USB4105-GF-A`)** | **Terminal Rear (`Y = +58.00`):** Host `X = -14.00`, Hub Port 1 `X = +14.00`, **`Z = 10.50`**, stadium cutout `9.6 × 3.8` (`+2.00 mm` solid aluminum above `Z = 6.70` diffuser).<br>**OwO Pad Rear (`Y = 0.00`):** Standalone `X = -26.00`, **`Z = 10.00`**, stadium cutout `9.6 × 3.7`. | `USB4105` H=`3.16`: Term PCB top `8.90 + 1.58 = 10.48 ≈ 10.50`; Pad PCB top `8.40 + 1.58 = 9.98 ≈ 10.00`. |
| **OwO Pad Upper Shell & Key Stack** | `78.0 × 40.0`, `Z = 6.70 → 20.00` (`CY = -20.00`, corner `R = 1.80`, inner cavity `74.0 × 36.0`, ceiling `Z = 17.80`, `2.00` walls). Key well: `58.50 × 19.00` at **`Y_keys = -22.50`** (`8.00` front rim, `13.00` rear bay, `9.75` cheeks). `3×` MX switches at `X = [-19.05, 0.00, +19.05], Y = -22.50`. FR-4 switch plate: `71.6 × 24.4` (`CY = -23.20`, `Z = 11.90 → 13.40`, `14.0 × 14.0` cutouts). Poron foam: `64.0 × 20.0` (`Z = 8.50 → 11.80`). XDA PBT caps (`18.14 × 18.14 × 8.58`): `Z = 19.62 → 28.20` (`27.60` dish). | `build_blowout.py` L1878–1927 |
| **PCBs & Fasteners** | **Terminal PCB:** `70.0 × 48.0 × 1.60`, `CY = +30.00` (`Y ∈ [6.0, 54.0]`), `Z = 7.30 → 8.90`, `R = 1.40`; `4× M2.5×8` Torx CSK at `(±30.50, 10.00)` & `(±30.50, 50.00)` (`Ø2.7` PCB / `Ø2.6` brass); `FH35C` ZIF at `(+0.80, 21.80)`; `ESP32-S3` at `(-21.80, 28.00)` antenna `-X`.<br>**Pad PCB:** `72.0 × 34.5 × 1.60`, `CY = -19.25` (`Y ∈ [-36.50, -2.00]`), `Z = 6.80 → 8.40`, `R = 1.20`; `4× M2×6` Torx CSK at `(±33.00, -33.20)` & `(±33.00, -13.00)` (`Ø2.3` PCB / `Ø2.2` brass); Kailh underside bottom `Z = 4.95` (`+1.25 mm` above `3.70` brass pocket). | Zero-overlap verified in `build_blowout.py` |

### 2.3 Machine-Readable Parameter Contract (`s1_canonical_datums.json`)

Store canonical parameters in Python (`hardware/mcad/*/spec.py`) and/or JSON (`s1_canonical_datums.json`). Both `build123d` solid generators and the Blender `cad_import_bridge.py` QC script read the exact same datums to assert `≤ 0.10 mm` silhouette/datum drift.

```json
{
  "schema": "owo-s1-datums-v1",
  "adr": "ADR-0010",
  "units": "mm",
  "frame": { "up": "+Z", "front_dock_plane_y": 0.0, "desk_plane_z": 0.0 },
  "plinth_coplanar": {
    "foot_z": [0.0, 1.0],
    "foot_recess_z": 1.45,
    "brass_z": [1.0, 4.5],
    "brass_chamfer_bot": 0.70,
    "brass_chamfer_top": 0.42,
    "diffuser_z": [4.5, 6.7],
    "diffuser_inset": 0.60,
    "diffuser_chamfer": 0.16,
    "shell_z0": 6.7,
    "corner_r": 1.80,
    "cnc_chamfer": 0.50
  },
  "terminal_s1": {
    "size_xyz": [78.0, 58.0, 47.0],
    "y_span": [0.0, 58.0],
    "front_wall_h": 20.0,
    "slope_deg": 35.0,
    "slope_run_y": 38.56,
    "slope_len": 47.0731,
    "crown_depth_y": 19.44,
    "wall_thickness": 2.50,
    "roof_thickness": 2.50,
    "ballast_xy_z": { "w": 68.8, "d": 46.8, "z": [4.1, 6.2], "relief_wh_z": [46.0, 24.0, 5.1] },
    "flank_ribs": {
      "count_per_side": 6,
      "height": 1.65,
      "depth": 1.15,
      "bevel": 0.16,
      "y_back": 53.0,
      "z_and_y_front": [
        [13.5, 5.50], [18.8, 5.50], [23.8, 11.31],
        [28.8, 18.45], [33.8, 25.59], [38.8, 32.73]
      ]
    },
    "amoled": {
      "center_xyz": [0.0, 19.28, 33.50],
      "tilt_x_deg": 35.0,
      "glass_wh_t": [51.56, 38.72, 0.50],
      "active_wh": [48.96, 36.72],
      "pocket_wh_d": [52.16, 39.32, 0.65],
      "fpc_slot_wh_offset": [18.5, 4.8, -14.2]
    },
    "pcb": {
      "size_xy": [70.0, 48.0],
      "cy": 30.0,
      "z": [7.3, 8.9],
      "corner_r": 1.4,
      "screws_m25_xy": [[-30.5, 10.0], [30.5, 10.0], [-30.5, 50.0], [30.5, 50.0]],
      "fh35c_zif_xy": [0.8, 21.8],
      "esp32_center_xy": [-21.8, 28.0],
      "hall_drv5032_xy": [-16.5, 9.2]
    },
    "rear_usbc": { "x": [-14.0, 14.0], "y": 58.0, "z": 10.5, "cutout_wh": [9.6, 3.8] }
  },
  "owo_pad": {
    "size_xyz": [78.0, 40.0, 20.0],
    "y_span": [-40.0, 0.0],
    "wall_thickness": 2.00,
    "key_well_wh": [58.50, 19.00],
    "y_keys": -22.5,
    "key_pitch": 19.05,
    "keycap_z": [19.62, 28.20],
    "switch_plate": { "wh": [71.6, 24.4], "cy": -23.2, "z": [11.9, 13.4] },
    "poron_foam": { "wh": [64.0, 20.0], "cy": -22.5, "z": [8.5, 11.8] },
    "pcb": {
      "size_xy": [72.0, 34.5],
      "cy": -19.25,
      "z": [6.8, 8.4],
      "corner_r": 1.2,
      "screws_m2_xy": [[-33.0, -33.2], [33.0, -33.2], [-33.0, -13.0], [33.0, -13.0]]
    },
    "rear_usbc": { "x": -26.0, "y": 0.0, "z": 10.0, "cutout_wh": [9.6, 3.7] }
  },
  "magnetic_dock": {
    "y_plane": 0.0,
    "z_center": 14.8,
    "pogo_x": [-3.81, -1.27, 1.27, 3.81],
    "magnet_x": [-16.5, 16.5],
    "magnet_od_len": [6.0, 3.0],
    "align_step_wh_d_z": [73.0, 9.8, 1.0, 14.4]
  },
  "qc_tolerances": {
    "envelope_max_drift_mm": 0.10,
    "coplanar_plinth_max_step_mm": 0.02,
    "min_pcb_clearance_mm": 0.50,
    "min_usbc_plug_hood_wh_mm": [12.5, 7.0]
  }
}
```

---

## 3. Pre-Manufacturing Reverse Loop (`build123d` / KiCad `.step` → Headless Blender QC Gate)

### 3.1 Cleanest Zero-Friction Mac Mini Headless Import Path

Verified against this Mac mini's installed `ADR-0014` environment:
- **Installed:** `/Applications/Blender.app/Contents/MacOS/Blender` (**Blender `5.2.1 LTS`**, arm64 Metal GPU), `/opt/homebrew/bin/uv` with `hardware/pyproject.toml` (**`build123d` + `cadquery-ocp-novtk` + `cairosvg` + `pytest`**), **KiCad 10** (`kicad-cli`), and optional **FreeCAD** (`/Applications/FreeCAD.app`).
- **Built-in Blender `5.2.1 LTS` importers:** `io_scene_gltf2` (`.glb`/`.gltf`), native C++ `wm.usd_import` (`.usd`/`.usdz`), native C++ `wm.obj_import` (`.obj`), `io_scene_fbx` (`.fbx`), `wm.stl_import` (`.stl`).

| Path | How It Runs Headlessly on Mac Mini | Verdict |
|---|---|---|
| **Primary (Pre-Mfg Gate — `.step` → `.glb` via `cascadio` or `build123d`)** | Export **exact PCBWay `.step`** from `build123d` (`export_step`) and `kicad-cli pcb export step` → convert headlessly via `uv run --with cascadio --with trimesh` (`tol_linear=0.01 mm`, `tol_angular=0.1 rad`, preserves XCAF part names & colors, scales `mm → m`) → `cad_import_bridge.py` (`bpy.ops.import_scene.gltf(...)`) in Blender `5.2.1 LTS`. | **RECOMMENDED GATE.** Audits the **exact `.step` bytes** uploaded to PCBWay (catches STEP face drops, unit bugs, and missing bodies), requires zero GUI clicks, and preserves 1-object-per-body hierarchy for BVH + PBR auto-binding. |
| **WIP Fast Path (Direct `build123d` `.glb` / `.obj` / `.stl`)** | Export `.glb` / `.obj` / `.stl` directly from the same `build123d` script that writes `.step` → native Blender `cad_import_bridge.py` import. | **Zero conversion step** for rapid mid-CAD checks; still require the `.step → .glb` pass before releasing funds to PCBWay. |
| **Avoid** | Commercial Blender STEPper addon (GUI/ABI fragile on Blender 5.2), Autodesk Fusion cloud exports, or merged `.stl` (loses body hierarchy & vertex normals). | **REJECT.** |

**Required CAD Component Naming Convention** (enables 100% automatic PBR shader binding + BVH allow-listing in `cad_import_bridge.py` without manual Blender clicking):
- `TERM_Shell_6061`, `TERM_BrassBase_C360`, `TERM_Diffuser_PC`, `TERM_Foot_Silicone`, `TERM_PCB_Main`, `TERM_PCB_*` (3D ECAD components exported via `kicad-cli pcb export step`), `TERM_AMOLED_Bare`, `TERM_AMOLED_VHB`, `TERM_AMOLED_Glass`, `TERM_Pogo_829`, `TERM_Magnet_L/R`, `TERM_Screw_M25_*`
- `PAD_Shell_6061`, `PAD_BrassBase_C360`, `PAD_Diffuser_PC`, `PAD_Foot_Silicone`, `PAD_PCB_Main`, `PAD_PCB_*`, `PAD_Plate_FR4`, `PAD_Foam_Poron`, `PAD_Switch_*`, `PAD_Keycap_*`, `PAD_Target_399`, `PAD_Magnet_L/R`, `PAD_Screw_M2_*`

### 3.2 Automated Pre-Mfg Visual & BVH Audit Script (`scripts/qc/verify_step_gate.py`)

One deterministic headless command executes all three verification gates on every release candidate (`revA`, `revB`, `v1.0`):

```bash
TMPDIR="${OWO_TMP_DIR:-${TMPDIR:-/tmp}}" /Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --python scripts/qc/verify_step_gate.py -- --step hardware/releases/revA/pcbway/owo_s1_assembly.step --datums hardware/cad/s1_canonical_datums.json --out "${OWO_TMP_DIR:-${TMPDIR:-/tmp}}/owo-terminal/qc/revA"
```

#### Gate 1 — Zero-Collision BVH Sweep & Datum-Drift Audit (Hard Pass/Fail)
Reuses the exact `BVHTree.FromPolygons(...)` pattern already proven in `build_render.py` (L2249–2330), extended to full CAD + ECAD assemblies:
1. **Envelope & Coplanar Plinth Check:** Evaluate world vertices of `TERM_*` and `PAD_*` bodies against `s1_canonical_datums.json`:
   - Overall Terminal bbox = `78.00 × 58.00 × 47.00 mm` (`|Δ| ≤ 0.10 mm`); Pad bbox = `78.00 × 40.00 × 20.00 mm` (`|Δ| ≤ 0.10 mm`).
   - Coplanar light bar check: `|Z_min(TERM_Diffuser) - Z_min(PAD_Diffuser)| ≤ 0.02 mm` (target `4.50`), `|Z_max(TERM_Diffuser) - Z_max(PAD_Diffuser)| ≤ 0.02 mm` (target `6.70`), and identical `1.00–4.50 mm` check on brass skirts.
2. **All-Pairs Mechanical + 3D ECAD BVH Sweep:** Build a `BVHTree` per imported CAD/ECAD mesh body and test all pairs `(A, B)` **excluding only an explicit allow-list** of intentional contacts (screws-in-tapped-holes, compressed pogo-tip-to-target, switch-snapped-in-plate, glass-on-VHB, FPC-in-ZIF). Hard-fail (`exit 1`) on:
   - Any 3D KiCad 10 PCB component (`ESP32-S3`, `USB4105`, `FH35C`, `Kailh` hot-swap sockets, tall passives) intersecting `*_Shell_6061`, `*_BrassBase_C360`, `*_Diffuser_PC`, or `TERM_AMOLED_Bare`.
   - Any clearance violation `< 0.50 mm` between Terminal PCB bottom (`Z = 7.30`) and stepped brass ballast (`Z = 6.20`), or Pad Kailh socket bottom (`Z = 4.95`) and brass pocket floor (`Z = 3.70`).
3. **Ergonomic `MediumRightHand` Check:** Append `MediumRightHand` from `$OWO_TMP_DIR/owo-terminal/assets/medium_hand.blend` at `(0.0, -22.5, 0.0) mm` (exact `build_render.py` L2260–2410 routine) and assert `0` overlaps against `PAD_Shell_6061`, `TERM_Shell_6061`, and all `3×` `PAD_Keycap_*`, logging upright/slouched sightline JSON telemetry (`qc_report.json`).
4. **Synthetic USB-C Plug Overmold Gauge Sweep:** Spawn worst-case `12.5 × 7.0 × 18.0 mm` (rounded stadium) USB-C plug hoods at `(-14.0, +58.0, 10.5)`, `(+14.0, +58.0, 10.5)`, and `(-26.0, 0.0, 10.0)` (detached Pad) and assert **`0` BVH overlaps** against aluminum shell chamfers, brass skirt, and diffuser rim.

#### Gate 2 — 4× Automated Macro Close-Up Inspection Plates (`1280×720`, 64 spp, Cycles Metal)
Rendered automatically from locked engineering cameras derived directly from `s1_canonical_datums.json` so a human signs off every high-risk CNC/assembly seam in 30 seconds:

| Plate | File | Camera `loc → target` (mm) & Lens | What It Proves Before CNC Spend |
|---|---|---|---|
| **Macro A** | `qc_01_usbc_clearance.png` | `(+48, +148, +32) → (0, +58, +10.5)`, `85 mm` (+ inset on Pad `X = -26, Y = 0, Z = 10`) | `USB4105` recession depth, `9.6 × 3.8` cutout alignment, `+2.0 mm` solid wall above diffuser, and worst-case `12.5 × 7.0` plug hood clearance (semi-transparent ghost plug overlay). |
| **Macro B** | `qc_02_pogo_magnet_dock.png` | `(-78, -58, +24) → (0, 0, +14.8)`, `100 mm` (split: `8 mm` hover + X-plane cutaway at docked `Y = 0`) | `Mill-Max 829` spring plunger alignment to `Mill-Max 399` gold pads (`±1.27 / ±3.81`), `1.0 mm` CNC alignment step seating, `±16.5 mm` N52 magnet bores & `DRV5032` Hall alignment [Superseded by ADR-0012: 5-pin 829-22-005 / 399-10-105 resistive POGO_DOCK_ID, zero DRV5032]. |
| **Macro C** | `qc_03_coplanar_lightbar.png` | `(-145, -8, +8.5) → (-39, 0, +5.6)`, `135 mm` telephoto side-on | Laser-level `0.00 mm` continuity of `Z = 1.0–4.5` brass skirt and `Z = 4.5–6.7` glowing smoky PC Diffuser Rim across the `Y = 0.0` dock seam (no dark gap, no vertical step). |
| **Macro D** | `qc_04_amoled_bezel_fpc.png` | `(-65, -45, +82) → (0, +19.3, +33.5)`, `90 mm` (+ transparent-shell X-ray toggle) | `0.30 mm` uniform cover-glass reveal, flush `35.0°` seating, `0.50 mm` ramp-side chamfer cleanly framing glass, and kink-free static FPC curve into `FH35C` ZIF (`R_bend ≥ 1.5 mm`). |

#### Gate 3 — Final Launch 4K Hero Renders & 360° Turntable (Straight from Frozen `.step`)
Once Gates 1 & 2 return `PASS`, run the same script with `--mode hero` (auto-binding calibrated shaders from `build_render.py`: bead-blasted `#16181C` 6061, brushed `C36000` brass, volumetric smoky PC `IOR 1.585` + `12` transmission bounces, pure-`#000000` emissive `600×450` OLED, charcoal felt + walnut desk, `AgX - Punchy`, Metal GPU):
- **4K Hero Stills (`3840×2160`, `256` samples + OIDN):**
  1. `hero_01_docked_34_4k.png` — Docked pair + 1:1 LEGO `3039`/`3069` scale reference (README / Wooting pitch hero)
  2. `hero_02_dark_desk_rgb_4k.png` — Low-key desk showcase highlighting coplanar teal→amber RGB light bar
  3. `hero_03_detached_rear_4k.png` — Unbroken CNC rear wall (`2×` USB-C only) + standalone OwO Pad
  4. `hero_04_exploded_cad_4k.png` — True `build123d` CAD + KiCad 10 3D ECAD PCB exploded view for gift-box insert & docs
- **360° Turntable MP4 (`1920×1080`, `120` frames @ `30 fps`, `96` samples):** Orbit camera at `r = 260 mm, Z = 120 mm` looking at `(0, +9, +20) mm`, stitched headlessly via `ffmpeg -framerate 30 -i frame_%04d.png -c:v libx264 -pix_fmt yuv420p -crf 16 owo_s1_turntable_360.mp4`.

---

## 4. Pre-PCBWay Sign-Off Checklist

Before submitting any CNC / PCBA order to PCBWay (`hardware/releases/<rev>/pcbway/`):

- [ ] `build123d` MCAD solids built strictly from canonical datums (`Z-up` frame) with KiCad 10 3D PCB `.step` exports (`kicad-cli pcb export step`) verified in the assembly.
- [ ] Frozen `.step` converted headlessly via `cascadio` → `.glb` and audited by `cad_import_bridge.py` / `verify_step_gate.py` (`exit 0`, zero unintended BVH overlaps, `≤ 0.10 mm` silhouette drift, `≤ 0.02 mm` coplanar plinth step).
- [ ] All 4 macro QC plates (`qc_01`–`qc_04`) visually verified by human reviewer.
- [ ] 4K hero stills & 360° turntable generated directly from the **same frozen `.step`** archived in `hardware/releases/<rev>/`.
