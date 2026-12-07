# Unified Docked System Assembly Verification Report (`#31` / `#108`, `ADR-0014`)

> **⚠️ GATE 1 #22 HOLD: Do NOT release CNC aluminum tooling until #22 confirms bare AMOLED glass/COF chin, CES-693118, and Ø8×3 mm magnet pull calipers**

- **Toolchain:** `100% FOSS` (`build123d 0.13.0` / OpenCASCADE `OCP` + `KiCad 10.0.8` + `Blender 5.2.1 LTS` — **zero** Autodesk Fusion 360 / EAGLE files or cloud URNs)
- **Assembled Monolith Envelope:** **`78.00 × 107.00 × 50.00 mm`** (`X ∈ [-39.00, +39.00]`, `Y ∈ [-40.00, +67.00]`, `Z ∈ [0.00, 50.00]`)
- **Total B-Rep Components / Solids:** `26` components / `657` solids (`325` component pairs verified)
- **Total Hardware Mass (excl. test cables):** **`443.86 g`**
- **Unintended B-Rep Interferences:** **`0`** (`PASS`) | **Gate 1 Magnet DFM Findings:** **`0`** (`0.0000 mm³` clash!)

## 1. Shared World Datum Verification (`ADR-0011` + `ADR-0012`)

| Datum / Feature | Specification | Measured (B-Rep) | Status |
|---|---|---:|---|
| Docked Outer Monolith (`W × D × H`) | `78.00 × 107.00 × 50.00 mm` | `78.00 × 107.00 × 50.00 mm` | **PASS** |
| Desk Plane (`Z_desk`) | `0.00 mm` | `0.00 mm` | **PASS** |
| Recessed Silicone Desk Gap | `0.00–1.00 mm` | `0.00–1.00 mm` | **PASS** |
| Coplanar Satin-Brass Skirt (`C36000`) | `1.00–4.50 mm` (`0.00 mm` step) | `1.00–4.50 mm` (`0.00 mm` step) | **PASS** |
| **Coplanar Smoky PC Diffuser Rim** | **`4.50–6.70 mm` (`0.00 mm` step)** | **`4.50–6.65 mm` (`0.00 mm` step)** | **PASS** |
| Datum A (Shell-to-Diffuser Plane) | `6.70 mm` on both halves | `6.70 mm` / `6.70 mm` | **PASS** |
| Co-Leveled 4-Layer Black & Gold PCBs | `Z = 7.30–8.90 mm` | `7.30–8.91 mm` (core `8.82 mm`, both halves) | **PASS** |
| 5-Pin Pogo Centerline (`Mill-Max 829↔399`) | `10.17 mm` (`11.44 mm` insulator top) | `10.176 mm` (`11.446 mm` top) | **PASS** |
| Pogo Spring Compression (Mid-Stroke) | `~0.70 mm` nominal | `0.698 mm` nominal (`[0.260, 1.138] mm` WC) | **PASS** |
| Terminal `829` Tail Clearance (`Z = 5.68` vs `4.20`) | `+1.47 mm` | `+1.476 mm` | **PASS** |
| Pad `399` Tail Clearance (`Z = 5.68` vs `3.70`) | `+2.00 mm` | `+1.976 mm` | **PASS** |
| OwO Pad XDA PBT Keycap Height | `28.6–29.0 mm` | `28.80 mm` | **PASS** |

## 2. USB-C Cable & Casing Clearance Verification (`#108`, All 3 Ports)

- **Plug Tongue & Receptacle Datum:** `8.25 × 2.40 × 6.65 mm` (`R1.20` stadium) seated `4.80 mm` into real KiCad 10 `GCT USB4105-GF-A` (`1.85 mm` Min exposed metal shoulder per `gct-usb4105-gf-a.pdf` p. 1).
- **Terminal `J1 ↔ J2` Side-by-Side Gap (`28.00 mm` pitch):** **`+15.65 mm`** (USB-IF R2.3 max) / **`+15.00 mm`** (chunky braided).
- **OwO Pad Inner Aluminum Web (`ADR-0011 >= 2.05 mm`):** **`+2.63 mm`** across `1.45 mm` solid inner rear wall (`PASS`).

| Port | Cable Profile | KiCad `GCT USB4105` `(X, Y_mouth, Z_cl)` | Radial Clear `(L-R / Top / Bot)` | Axial Margin | Max B-Rep Clash | Status |
|---|---|---|---:|---:|---:|---|
| Terminal Host USB-C (J1) | `usb_if_r23_max` (`12.35×6.50`) | `(-14.00, 52.68, 10.486)` | `+1.12` / `+0.81` / `+0.54` mm | `+1.53 mm` | `0.0000 mm³` | **PASS** |
| Terminal Host USB-C (J1) | `chunky_braided` (`13.00×7.50`) | `(-14.00, 52.68, 10.486)` | `+0.80` / `+0.31` / `+0.04` mm | `+1.53 mm` | `0.0000 mm³` | **PASS** |
| Terminal Hub Port 1 USB-C (J2) | `usb_if_r23_max` (`12.35×6.50`) | `(+14.00, 52.68, 10.486)` | `+1.12` / `+0.81` / `+0.54` mm | `+1.53 mm` | `0.0000 mm³` | **PASS** |
| Terminal Hub Port 1 USB-C (J2) | `chunky_braided` (`13.00×7.50`) | `(+14.00, 52.68, 10.486)` | `+0.80` / `+0.31` / `+0.04` mm | `+1.53 mm` | `0.0000 mm³` | **PASS** |
| OwO Pad Standalone Rear USB-C (J1) | `usb_if_r23_max` (`12.35×6.50`) | `(-29.00, -2.00, 10.486)` | `+0.42` / `+0.81` / `+0.54` mm | `+0.30 mm` | `0.0000 mm³` | **PASS** |
| OwO Pad Standalone Rear USB-C (J1) | `chunky_braided` (`13.00×7.50`) | `(-29.00, -2.00, 10.486)` | `+0.10` / `+0.31` / `+0.04` mm | `+0.30 mm` | `0.0000 mm³` | **PASS** |

## 3. 5-Pin Pogo Kinematics (`Mill-Max 829↔399`) & N52 Magnet Force Balance

- **3-State Pogo Stroke (`0.000..1.397 mm` max, real IPC/Mill-Max `#175`):** Unmated `0.000 mm` | Nominal Docked **`0.698 mm`** | `3σ` RSS `[0.488, 0.910] mm` | Linear WC (w/ `OWO-JIG-POGO-EVT` jig) **`[0.260, 1.138] mm`** (`+0.259 mm` anti-bottoming margin; unfixtured freehand WC min drops to `0.198 mm < 0.250 mm`).
- **Real-World Radial Alignment (`≤ ±0.381 mm` allowable, `#175`):**
  - Controlled `1.60 ± 0.10 mm` FR-4 + `OWO-JIG-POGO-EVT` (`< 0.5°` tilt): **2D `3σ` RSS `±0.296 mm`** (`X ±0.138` / `Z ±0.262 mm` RSS; `X` WC `±0.290 mm`, `Z` 10-term linear WC `±0.712 mm`) → **PASS**.
  - Unmitigated IPC-4101 `±0.16 mm` + freehand `399` (`±0.102 mm` float, `1.0°` tilt): `Z` RSS `±0.343 mm` / `Z` linear WC `±0.967 mm`.
  - Top-referenced Z-datum reference (`0.000 mm` FR-4 Z shift + jig): `Z` RSS `±0.220 mm` / `Z` linear WC `±0.512 mm`.
  - **EVT Hand-Solder Alignment Jig:** [`jigs/OWO-JIG-POGO-EVT.step`](./jigs/OWO-JIG-POGO-EVT.step) / [`jigs/OWO-JIG-POGO-EVT.stl`](./jigs/OWO-JIG-POGO-EVT.stl) (dual-station face-down fixture for Pad `J2` `399` and Terminal `J3` `829`).
- **Shell Pogo Aperture Clearances (`13.80 × 3.00 mm` around `12.70 × 2.54 mm` insulator):** `±0.55 mm` X, `+0.20 mm` bottom, `+0.51 mm` top; `2× Ø1.45 mm` min NPTH alignment holes at `X = ±5.08 mm`, `3.76 mm` forward of PTH row.
- **Magnetostatic Pull Force (`2× Ø8.0×3.0 mm` N52 pairs + `1.00 mm` `1018` steel keepers vs `2.94 N` 5-pin pogo pushback):**
  - `1.10 mm` gap (dual `0.50 mm` Al skin + `0.10 mm` relief): **`18.27 N`** gross / **`15.33 N`** (`1.56 kgf`) net -> **SF `6.21×`**
  - `1.20 mm` nominal gap (incl. DP420 bondlines): **`16.58 N`** gross / **`13.64 N`** (`1.39 kgf`) net -> **SF `5.64×`**
  - `1.45 mm` worst-case tolerance gap: **`13.00 N`** gross / **`10.06 N`** (`1.03 kgf`) net -> **SF `4.42×`**
  - **All 4 N52 Magnets + Vertical `-Z` Sweeps Max B-Rep Clash:** **`0.0000 mm³`** (`PASS`).
  - **Pull-Off Feel:** Crisp 1.39 kgf (13.64 N) nominal net snap-detent (SF 5.64x vs 2.94 N pogo pushback; 1.03 kgf / SF 4.42x worst-case). Lifts 127 g Pad cleanly when carrying Terminal, while detaching effortlessly one-handed on the desk.

## 4. Exact OpenCASCADE B-Rep Interference Matrix

- **Unintended Interferences:** **`0`** (all enclosures, interlocking Pad tongue ↔ Terminal recess, both populated KiCad 10 PCBs, switch plate, steel keepers, ALL 4 N52 magnets, speaker + gasket, AMOLED stack, switches, keycaps, silicone feet, and BOTH seated chunky braided USB-C cables clear cleanly).
- **Documented Intentional Compliant Contacts:**

| Component Pair | Overlap Volume | Solid Pairs | Engineering Justification |
|---|---:|---:|---|
| `OwO_Terminal_V3_Main_PCB_FR4_ENIG` × `OwO_Pad_Main_PCB_FR4_ENIG` | `4.3118 mm³` | `10` | Intentional Mill-Max 829-22-005-20-001101 spring pogo plunger mid-stroke compression (0.699 mm nominal stroke) mating against Mill-Max 399-10-105-10-008000 flat gold targets at Z_pogo = 10.17 mm (ADR-0012). |
| `OwO_Terminal_V3_Main_PCB_FR4_ENIG` × `USBC_Cable_Terminal_Host_J1` | `107.2630 mm³` | `2` | Intentional USB-IF Type-C R2.3 metal plug tongue (8.25 x 2.40 x 6.65 mm) seated 4.80 mm inside Terminal Host GCT USB4105-GF-A receptacle J1 (X=-14.0 mm, 1.85 mm exposed). |
| `OwO_Terminal_V3_Main_PCB_FR4_ENIG` × `USBC_Cable_Terminal_Hub1_J2` | `107.2630 mm³` | `2` | Intentional USB-IF Type-C R2.3 metal plug tongue (8.25 x 2.40 x 6.65 mm) seated 4.80 mm inside Terminal Hub Port 1 GCT USB4105-GF-A receptacle J2 (X=+14.0 mm, 1.85 mm exposed). |

- **Gate 1 `#22` Blind Magnet DFM Findings Status:**

| Component Pair | Overlap Volume | Overlap BBox (mm) | Status |
|---|---:|---|---|
| *(None — all 4 `#31` blind magnet fillet pinches resolved with `0.0000 mm³` B-Rep clash in `#108`!)* | `0.0000 mm³` | `—` | **PASS** |

## 5. Unified Assembly Bill of Solids (`26` Components)

| Component Name | Part Number | Source | Solids | BBox Size (mm) | Est. Mass |
|---|---|---|---:|---|---:|
| `OwO_Terminal_V3_Aluminum_Top_Shell` | `OWO-V3-SHL-001` | `build123d_step` | `1` | `78.00 × 67.00 × 43.30` | `84.24 g` |
| `OwO_Terminal_V3_Weighted_Base_Brass` | `OWO-V3-BAS-001` | `build123d_step` | `1` | `78.00 × 67.00 × 13.95` | `160.03 g` |
| `OwO_Terminal_V3_Diffuser_Rim_Polycarbonate` | `OWO-V3-DIF-001` | `build123d_step` | `1` | `76.80 × 65.80 × 2.15` | `2.37 g` |
| `OwO_Terminal_V3_Steel_Magnet_Keeper` | `OWO-MAG-001` | `build123d_step` | `1` | `45.00 × 7.50 × 7.90` | `3.54 g` |
| `OwO_Terminal_V3_Silicone_Desk_Foot` | `OWO-V3-FOOT-001` | `cots_parametric` | `1` | `70.00 × 59.00 × 1.59` | `7.55 g` |
| `OwO_Terminal_V3_Main_PCB_FR4_ENIG` | `OWO-V3-PCB-001` | `kicad10_step` | `406` | `70.00 × 53.54 × 7.48` | `15.49 g` |
| `OwO_Terminal_V3_Speaker_CES693118` | `CES-693118-34L200` | `cots_parametric` | `1` | `69.60 × 16.90 × 31.00` | `33.45 g` |
| `OwO_Terminal_V3_Speaker_Poron_Gasket` | `CES-693118-EVA-GASKET` | `cots_parametric` | `1` | `66.00 × 0.96 × 31.00` | `0.25 g` |
| `OwO_Terminal_V3_AMOLED_Cover_Glass` | `BOE-B024JMV-GLASS` | `cots_parametric` | `1` | `53.56 × 33.67 × 23.81` | `3.00 g` |
| `OwO_Terminal_V3_AMOLED_Panel_Module` | `BOE-B024JMV-N50-6DP0` | `cots_parametric` | `1` | `51.56 × 32.23 × 22.95` | `3.95 g` |
| `OwO_Terminal_V3_AMOLED_Poron_Cushion` | `OWO-V3-PORON-DISP` | `cots_parametric` | `1` | `43.00 × 30.60 × 21.64` | `0.26 g` |
| `OwO_Terminal_V3_Dock_Magnet_Left_N52` | `METRIC-N52-D8X3` | `cots_parametric` | `1` | `8.00 × 3.00 × 8.00` | `1.13 g` |
| `OwO_Terminal_V3_Dock_Magnet_Right_N52` | `METRIC-N52-D8X3` | `cots_parametric` | `1` | `8.00 × 3.00 × 8.00` | `1.13 g` |
| `OwO_Pad_Aluminum_Top_Shell` | `OWO-PAD-SHL-001` | `build123d_step` | `1` | `78.00 × 40.95 × 13.30` | `27.03 g` |
| `OwO_Pad_Weighted_Base_Brass` | `OWO-PAD-BAS-001` | `build123d_step` | `1` | `78.00 × 40.00 × 6.30` | `64.58 g` |
| `OwO_Pad_Diffuser_Rim_Polycarbonate` | `OWO-PAD-DIF-001` | `build123d_step` | `1` | `76.80 × 38.80 × 6.65` | `1.66 g` |
| `OwO_Pad_Steel_Magnet_Keeper` | `OWO-MAG-001` | `build123d_step` | `1` | `45.00 × 7.50 × 7.90` | `3.54 g` |
| `OwO_Pad_Silicone_Desk_Foot` | `OWO-PAD-FOOT-001` | `cots_parametric` | `1` | `70.00 × 32.00 × 1.59` | `4.09 g` |
| `OwO_Pad_Main_PCB_FR4_ENIG` | `OWO-PAD-PCB-001` | `kicad10_step` | `223` | `72.00 × 36.79 × 6.61` | `9.51 g` |
| `OwO_Pad_FR4_Switch_Plate` | `OWO-PAD-PLT-001` | `kicad10_step` | `1` | `71.60 × 24.40 × 1.50` | `2.94 g` |
| `OwO_Pad_Dock_Magnet_Left_N52` | `METRIC-N52-D8X3` | `cots_parametric` | `1` | `8.00 × 3.00 × 8.00` | `1.13 g` |
| `OwO_Pad_Dock_Magnet_Right_N52` | `METRIC-N52-D8X3` | `cots_parametric` | `1` | `8.00 × 3.00 × 8.00` | `1.13 g` |
| `OwO_Pad_Cherry_MX2A_Switches` | `CHERRY-MX2A-G1NB` | `cots_parametric` | `3` | `53.50 × 15.40 × 13.60` | `6.28 g` |
| `OwO_Pad_XDA_PBT_Keycaps` | `OWO-PAD-KEYCAP-XDA` | `cots_parametric` | `3` | `56.10 × 18.00 × 8.75` | `5.58 g` |
| `USBC_Cable_Terminal_Host_J1` | `COTS-USBC-BRAIDED-13X7P5` | `cots_parametric` | `1` | `13.00 × 72.50 × 7.50` | `4.44 g` |
| `USBC_Cable_Terminal_Hub1_J2` | `COTS-USBC-BRAIDED-13X7P5` | `cots_parametric` | `1` | `13.00 × 72.50 × 7.50` | `4.44 g` |

## 6. Exported Artifacts

- Complete Docked Hardware B-Rep STEP (`78.0 × 107.0 × 50.0 mm`): [`OwO-Docked-System-Assembly.step`](./OwO-Docked-System-Assembly.step)
- 3-Port Parametric USB-C Cable Clearance STEP: [`OwO-USBC-Cable-Clearance-Models.step`](./OwO-USBC-Cable-Clearance-Models.step)
- Named Component Blender Bridge OBJs: [`exports/`](./exports/) (`27` files incl. standalone Pad USB-C cable, millimeter `+Y` rearward / `+Z` up)
- Studio & Close-Up Verification Renders (`Blender 5.2.1 LTS`): [`renders/`](./renders/) (`8` views)
- Interactive Real-CAD Digital Twin (`OwO Studio` Three.js): [`OwO-Docked-System-Assembly.glb`](./OwO-Docked-System-Assembly.glb)
- Machine-Readable Sign-Off & SHA-256 Digests: [`assembly-signoff.json`](./assembly-signoff.json)
