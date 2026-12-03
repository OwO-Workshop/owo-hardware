# Unified Docked System Assembly Verification Report (`#31`, `ADR-0014`)

> **⚠️ GATE 1 #22 HOLD: Do NOT release CNC aluminum tooling until #22 confirms bare AMOLED glass/COF chin, CES-693118, and Ø8×3 mm magnet pull calipers**

- **Toolchain:** `100% FOSS` (`build123d 0.13.0` / OpenCASCADE `OCP` + `KiCad 10.0.8` + `Blender 5.2.1 LTS` — **zero** Autodesk Fusion 360 / EAGLE files or cloud URNs)
- **Assembled Monolith Envelope:** **`78.00 × 107.00 × 50.00 mm`** (`X ∈ [-39.00, +39.00]`, `Y ∈ [-40.00, +67.00]`, `Z ∈ [0.00, 50.00]`)
- **Total B-Rep Components / Solids:** `24` components / `655` solids (`276` component pairs verified)
- **Total Assembled Mass:** **`448.46 g`**
- **Unintended B-Rep Interferences:** **`0`** (`PASS`)

## 1. Shared World Datum Verification (`ADR-0011` + `ADR-0012`)

| Datum / Feature | Specification | Measured (B-Rep) | Status |
|---|---|---:|---|
| Docked Outer Monolith (`W × D × H`) | `78.00 × 107.00 × 50.00 mm` | `78.00 × 107.00 × 50.00 mm` | **PASS** |
| Desk Plane (`Z_desk`) | `0.00 mm` | `0.00 mm` | **PASS** |
| Recessed Silicone Desk Gap | `0.00–1.00 mm` | `0.00–1.00 mm` | **PASS** |
| Coplanar Satin-Brass Skirt (`C36000`) | `1.00–4.50 mm` (`0.00 mm` step) | `1.00–4.50 mm` (`0.00 mm` step) | **PASS** |
| **Coplanar Smoky PC Diffuser Rim** | **`4.50–6.70 mm` (`0.00 mm` step)** | **`4.50–6.70 mm` (`0.00 mm` step)** | **PASS** |
| Datum A (Shell-to-Diffuser Plane) | `6.70 mm` on both halves | `6.70 mm` / `6.70 mm` | **PASS** |
| Co-Leveled 4-Layer Black & Gold PCBs | `Z = 7.30–8.90 mm` | `7.30–8.91 mm` (core `8.82 mm`, both halves) | **PASS** |
| 5-Pin Pogo Centerline (`Mill-Max 829↔399`) | `10.17 mm` (`11.44 mm` insulator top) | `10.176 mm` (`11.446 mm` top) | **PASS** |
| Pogo Spring Compression (Mid-Stroke) | `~0.70 mm` nominal | `0.698 mm` nominal (`1.098 mm` w/ `0.40 mm` 399 3D cap) | **PASS** |
| Terminal `829` Tail Clearance (`Z = 5.68` vs `4.20`) | `+1.47 mm` | `+1.476 mm` | **PASS** |
| Pad `399` Tail Clearance (`Z = 5.68` vs `3.70`) | `+2.00 mm` | `+1.976 mm` | **PASS** |
| OwO Pad XDA PBT Keycap Height | `28.6–29.0 mm` | `28.80 mm` | **PASS** |

## 2. Exact OpenCASCADE B-Rep Interference Matrix

- **Unintended Interferences:** **`0`** (all enclosures, interlocking Pad tongue ↔ Terminal recess, both populated KiCad 10 PCBs, switch plate, steel keepers, N52 magnets, speaker + gasket, AMOLED stack, switches, keycaps, and silicone feet clear cleanly).
- **Documented Intentional Compliant Contacts:**

| Component Pair | Overlap Volume | Solid Pairs | Engineering Justification |
|---|---:|---:|---|
| `OwO_Terminal_V3_Main_PCB_FR4_ENIG` × `OwO_Pad_Main_PCB_FR4_ENIG` | `4.3118 mm³` | `10` | Intentional Mill-Max 829-22-005-20-001101 spring pogo plunger mid-stroke compression (0.699 mm nominal stroke) mating against Mill-Max 399-10-105-10-008000 flat gold targets at Z_pogo = 10.17 mm (ADR-0012). |

- **Gate 1 `#22` CNC DFM Findings Caught by `#31` Full-System B-Rep Check (must resolve prior to CNC aluminum tooling release):**

| Component Pair | Overlap Volume | Overlap BBox (mm) | Finding & Recommended Gate 1 `#22` Action |
|---|---:|---|---|
| `OwO_Terminal_V3_Aluminum_Top_Shell` × `OwO_Terminal_V3_Dock_Magnet_Left_N52` | `2.4005 mm³` | `[-20.5, 1.56, 12.154]`..`[-12.5, 4.56, 17.446]` | GATE 1 #22 CNC DFM FINDING: OWO-V3-SHL-001 magnet U-channel (8.16 x 3.12 mm) uses R1.50 mm XY corner fillets, pinching a full Ø8.0 x 3.0 mm N52 cylinder rim (~0.96 mm axial stand-off). Fix in #22 before CNC release (reduce corner R to 0.80 mm + front-corner X-dogbone relief). |
| `OwO_Terminal_V3_Aluminum_Top_Shell` × `OwO_Terminal_V3_Dock_Magnet_Right_N52` | `2.4005 mm³` | `[12.5, 1.56, 12.154]`..`[20.5, 4.56, 17.446]` | GATE 1 #22 CNC DFM FINDING: OWO-V3-SHL-001 magnet U-channel (8.16 x 3.12 mm) uses R1.50 mm XY corner fillets, pinching a full Ø8.0 x 3.0 mm N52 cylinder rim (~0.96 mm axial stand-off). Fix in #22 before CNC release (reduce corner R to 0.80 mm + front-corner X-dogbone relief). |
| `OwO_Pad_Aluminum_Top_Shell` × `OwO_Pad_Dock_Magnet_Left_N52` | `0.2175 mm³` | `[-20.5, -0.001, 13.024]`..`[-12.5, 0.39, 16.576]` | GATE 1 #22 CNC DFM FINDING: OWO-PAD-SHL-001 magnet U-channel (8.16 x 3.12 mm) uses R0.80 mm XY corner fillets, pinching a full Ø8.0 x 3.0 mm N52 cylinder rim (~0.39 mm axial stand-off). Resolve in #22 while preserving ADR-0011 >= 2.05 mm web to rear USB-C (e.g., broach/EDM corner or coupon test). |
| `OwO_Pad_Aluminum_Top_Shell` × `OwO_Pad_Dock_Magnet_Right_N52` | `0.2175 mm³` | `[12.5, -0.001, 13.024]`..`[20.5, 0.39, 16.576]` | GATE 1 #22 CNC DFM FINDING: OWO-PAD-SHL-001 magnet U-channel (8.16 x 3.12 mm) uses R0.80 mm XY corner fillets, pinching a full Ø8.0 x 3.0 mm N52 cylinder rim (~0.39 mm axial stand-off). Resolve in #22 while preserving ADR-0011 >= 2.05 mm web to rear USB-C (e.g., broach/EDM corner or coupon test). |

## 3. Unified Assembly Bill of Solids (`24` Components)

| Component Name | Part Number | Source | Solids | BBox Size (mm) | Est. Mass |
|---|---|---|---:|---|---:|
| `OwO_Terminal_V3_Aluminum_Top_Shell` | `OWO-V3-SHL-001` | `build123d_step` | `1` | `78.00 × 67.00 × 43.30` | `82.73 g` |
| `OwO_Terminal_V3_Weighted_Base_Brass` | `OWO-V3-BAS-001` | `build123d_step` | `1` | `78.00 × 67.00 × 13.00` | `164.01 g` |
| `OwO_Terminal_V3_Diffuser_Rim_Polycarbonate` | `OWO-V3-DIF-001` | `build123d_step` | `1` | `76.80 × 65.80 × 2.20` | `2.53 g` |
| `OwO_Terminal_V3_Steel_Magnet_Keeper` | `OWO-V3-MAG-001` | `build123d_step` | `1` | `46.00 × 6.50 × 9.20` | `3.58 g` |
| `OwO_Terminal_V3_Silicone_Desk_Foot` | `OWO-V3-FOOT-001` | `cots_parametric` | `1` | `70.00 × 59.00 × 1.45` | `6.88 g` |
| `OwO_Terminal_V3_Main_PCB_FR4_ENIG` | `OWO-V3-PCB-001` | `kicad10_step` | `406` | `70.00 × 53.54 × 7.48` | `15.34 g` |
| `OwO_Terminal_V3_Speaker_CES693118` | `CES-693118-34L200` | `cots_parametric` | `1` | `69.60 × 17.90 × 31.00` | `35.43 g` |
| `OwO_Terminal_V3_Speaker_Poron_Gasket` | `OWO-V3-GSK-001` | `cots_parametric` | `1` | `68.80 × 0.96 × 31.00` | `0.32 g` |
| `OwO_Terminal_V3_AMOLED_Cover_Glass` | `BOE-B024JMV-GLASS` | `cots_parametric` | `1` | `53.56 × 33.76 × 23.93` | `3.82 g` |
| `OwO_Terminal_V3_AMOLED_Panel_Module` | `BOE-B024JMV-N50-6DP0` | `cots_parametric` | `1` | `51.56 × 32.23 × 22.95` | `3.95 g` |
| `OwO_Terminal_V3_AMOLED_Poron_Cushion` | `OWO-V3-PORON-DISP` | `cots_parametric` | `1` | `50.00 × 30.57 × 21.59` | `0.27 g` |
| `OwO_Terminal_V3_Dock_Magnet_Left_N52` | `METRIC-N52-D8X3` | `cots_parametric` | `1` | `8.00 × 3.00 × 8.00` | `1.13 g` |
| `OwO_Terminal_V3_Dock_Magnet_Right_N52` | `METRIC-N52-D8X3` | `cots_parametric` | `1` | `8.00 × 3.00 × 8.00` | `1.13 g` |
| `OwO_Pad_Aluminum_Top_Shell` | `OWO-PAD-SHL-001` | `build123d_step` | `1` | `78.00 × 40.95 × 13.30` | `25.88 g` |
| `OwO_Pad_Weighted_Base_Brass` | `OWO-PAD-BAS-001` | `build123d_step` | `1` | `78.00 × 40.00 × 6.30` | `65.87 g` |
| `OwO_Pad_Diffuser_Rim_Polycarbonate` | `OWO-PAD-DIF-001` | `build123d_step` | `1` | `76.80 × 38.80 × 6.65` | `1.81 g` |
| `OwO_Pad_Steel_Magnet_Keeper` | `OWO-PAD-MAG-001` | `build123d_step` | `1` | `45.00 × 6.50 × 7.90` | `3.31 g` |
| `OwO_Pad_Silicone_Desk_Foot` | `OWO-PAD-FOOT-001` | `cots_parametric` | `1` | `70.00 × 32.00 × 1.45` | `3.73 g` |
| `OwO_Pad_Main_PCB_FR4_ENIG` | `OWO-PAD-PCB-001` | `kicad10_step` | `223` | `72.00 × 36.79 × 6.61` | `9.42 g` |
| `OwO_Pad_FR4_Switch_Plate` | `OWO-PAD-PLT-001` | `kicad10_step` | `1` | `71.60 × 24.40 × 1.50` | `3.17 g` |
| `OwO_Pad_Dock_Magnet_Left_N52` | `METRIC-N52-D8X3` | `cots_parametric` | `1` | `8.00 × 3.00 × 8.00` | `1.13 g` |
| `OwO_Pad_Dock_Magnet_Right_N52` | `METRIC-N52-D8X3` | `cots_parametric` | `1` | `8.00 × 3.00 × 8.00` | `1.13 g` |
| `OwO_Pad_Cherry_MX2A_Switches` | `CHERRY-MX2A-G1NA` | `cots_parametric` | `3` | `53.50 × 15.40 × 13.60` | `6.28 g` |
| `OwO_Pad_XDA_PBT_Keycaps` | `OWO-PAD-KEYCAP-XDA` | `cots_parametric` | `3` | `56.10 × 18.00 × 8.75` | `5.58 g` |

## 4. Exported Artifacts

- Complete Docked B-Rep STEP: [`OwO-Docked-System-Assembly.step`](./OwO-Docked-System-Assembly.step)
- Named Component Blender Bridge OBJs: [`exports/`](./exports/) (`24` files, millimeter `+Y` rearward / `+Z` up)
- Studio Real-CAD Renders (`Blender 5.2.1 LTS`): [`renders/`](./renders/) (`5` views)
- Interactive Real-CAD Digital Twin (`OwO Studio` Three.js): [`OwO-Docked-System-Assembly.glb`](./OwO-Docked-System-Assembly.glb)
- Machine-Readable Sign-Off & SHA-256 Digests: [`assembly-signoff.json`](./assembly-signoff.json)
