# OwO Terminal S1-Audio (`V3`) — Component-Level Blender Verification & PCB IC Blowout

Headless Blender `5.2.1 LTS` (Cycles Metal GPU) 1:1 millimeter build system for **`OwO Terminal S1-Audio (V3)`** (`78.0 × 67.0 × 50.0 mm`, [`ADR-0011`](../../adr/0011-v3-rear-audio-s1-and-p0-hardware-locks.md)) with **80 individual, verbose plain-English named Blender mesh objects** (`RULE-029`), zero merged monolith blobs, full chassis + PCB IC-level blowout modes, a Fusion-to-Blender CAD override hook (`docs/mfg-prep/08-blender-cad-verification-bridge.md`), and a clean component-level `.glb` export for interactive 3D inspection.

## Showcase Renders

| Plate | View | Key Verification Coverage |
|---|---|---|
| [`01_assembled_hero.png`](./01_assembled_hero.png) | Assembled Front 3/4 | `78.0 × 67.0 × 50.0 mm` silhouette, `20.0 mm` front dock wall, continuous `35.0°` Path B stepped AMOLED ramp, `6×` flank ribs, coplanar `Z = 4.5–6.7 mm` smoky PC light bar, co-lowered `Mill-Max 829` (`Z_pogo = 11.44 mm`) |
| [`02_xray_cutaway.png`](./02_xray_cutaway.png) | Translucent X-Ray Cutaway | Internal clearance of factory-sealed `Same Sky CES-693118-34L200` (`69.6 × 31.0 × 17.9 mm`), `1.0 mm` Poron gasket, curved 45-pin Kapton FPC into `Hirose FH35C`, captive `Ø8×3 mm` N52 magnets + `1018` steel keeper, and populated `70.0 × 48.0 mm` motherboard |
| [`03_full_chassis_and_ic_blowout.png`](./03_full_chassis_and_ic_blowout.png) | Full Chassis + IC Blowout | All **80 individual BOM objects** separated cleanly with zero 3D AABB overlaps — including brass base `-X` RF & pogo-tail relief pockets, rear audio stack, 5-layer display stack, dock magnet stack, and lifted board silicon |
| [`04_pcb_ic_level_blowout.png`](./04_pcb_ic_level_blowout.png) | PCB IC-Level Blowout | Bare `70.0 × 48.0 × 1.60 mm` 4-layer ENIG motherboard (`Z = 7.30–8.90 mm`) with every single IC, inductor, crystal, connector, `6×` reverse-mount `SK6812MINI-E` LEDs (dropped downward), `2× 22 µF 0805` audio bulk MLCCs, and `25×` local `0805`/`0603` passives exploded cleanly off the board |
| [`05_rear_grille_and_usbc.png`](./05_rear_grille_and_usbc.png) | Rear Micro-Dot Grille & USB-C | Sleek rear CNC micro-dot speaker grille (`X ∈ [-24, +24]`, `Z ∈ [18.5, 38.5]`, `Ø1.5 mm` staggered hex pitch `2.2 mm`, `1.5 mm` local rear web) centered cleanly above `2×` recessed `GCT USB4105-GF-A` USB-C cutouts (`X = ±14.0, Z = 10.5 mm`) |

![Assembled Hero](./01_assembled_hero.png)
![X-Ray Cutaway](./02_xray_cutaway.png)
![Full Chassis and IC Blowout](./03_full_chassis_and_ic_blowout.png)
![PCB IC-Level Blowout](./04_pcb_ic_level_blowout.png)
![Rear Micro-Dot Grille and USB-C](./05_rear_grille_and_usbc.png)

## Collection & Component Manifest

- Machine-readable JSON manifest: [`component_manifest.json`](./component_manifest.json)
- Human-readable BOM cross-reference table: [`component_manifest.md`](./component_manifest.md)
- Component-level binary `.glb` export (for Master Artifact 3D inspector): [`hardware/blender/terminal-v3/exports/owo_terminal_v3_components.glb`](../../../hardware/blender/terminal-v3/exports/owo_terminal_v3_components.glb)

All 80 individual named mesh objects live under root collection `OwO_Terminal_V3`:
- `Enclosure` (1): `CNC_Aluminum_Top_Shell`
- `Display_Assembly` (5): Cover glass, VHB gasket, bare AMOLED panel, `0.45 mm` Poron cushion, 45-pin FPC flex tail
- `Rear_Audio_Assembly` (3): `Same_Sky_CES_693118_Rear_Speaker_Module`, `1.0 mm` Poron/EPDM gasket, `JST-GH` wire harness
- `Dock_Magnet_Assembly` (3): `2× Ø8×3 mm` N52 magnets + `1.00 mm` `1018` steel bolted L-flange keeper
- `Plinth_And_Light_Bar` (3): `Smoky_Polycarbonate_Diffuser_Rim`, `CNC_Brass_Weighted_Base`, `Recessed_Silicone_Desk_Foot_Pad`
- `Fasteners` (6): `4×` M2.5×8 base Torx CSK + `2×` M2×4 keeper Torx cheese-head screws
- `Motherboard_PCB` (1): `Terminal_Motherboard_Four_Layer_PCB` (`70.0 × 48.0 × 1.60 mm`, `Z = 7.30–8.90 mm`)
- `Motherboard_ICs_And_Silicon` (20): `ESP32-S3-WROOM-1-N16R8`, `USB2514BI-AEZG`, `CP2102N-A02-GQFN24R`, `MAX98357AETE+T`, `LM27762DSSR`, `TPS562201DDCR`, `TDK SPM4020T-3R3M-LR`, `3× TPS2553DBVR`, `3× USBLC6-2SC6`, `TPS7A2033PDBVR`, `SN74LV1T34DBVR`, `DRV5032FADBZR`, `3× MMBT3904LT1G`, `Abracon 24 MHz` crystal
- `Motherboard_Connectors` (5): `Hirose FH35C`, `2× GCT USB4105`, `Mill-Max 829`, right-angle `JST SM02B-GHS-TB`
- `Motherboard_LEDs_And_Passives` (33): `6× SK6812MINI-E`, `2× 22 µF 0805` audio bulk MLCCs, and `25×` individual `0805`/`0603` decoupling/bias/CC passives

## Fusion-to-Blender Import Hook

Drop exported Fusion 360 `.glb`, `.obj`, `.stl`, or `.step` component meshes named `<Exact_Blender_Object_Name>.<ext>` into `hardware/mcad/exports/terminal-v3/` (or pass `--fusion-dir <path>`). `fusion_import_bridge.py` substitutes matching components automatically into their exact collections and logs `fusion_import` vs `procedural` per part in `component_manifest.json`.

## Reproduce Locally (Blender 5.2.1 LTS)

Run the automated headless test suite:

```bash
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --python hardware/blender/terminal-v3/test_terminal_v3_scene.py
```

Rebuild manifests, component-level `.glb`, and all 5 Metal Cycles renders:

```bash
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --python hardware/blender/terminal-v3/build_terminal_v3.py -- --render --samples 48 --export-glb hardware/blender/terminal-v3/exports/owo_terminal_v3_components.glb
```

## Downstream Engineering Coordination Note (`#7` / `#8`)

Anchoring the locked `70.0 × 48.0 mm` PCB front edge at `Y = 6.0 mm` for direct-solder `Mill-Max 829` mating (`Y = 0.0 mm`, `Z_pogo = 11.44 mm`) puts the PCB rear edge at `Y = 54.0 mm` inside the `67.0 mm` deep `V3` shell (`10.5 mm` ahead of the `Y = 64.5 mm` inner rear wall). This model keeps the locked `70.0 × 48.0 mm` PCB outline exact and keeps the rear `GCT USB4105-GF-A` ports aligned at `X = ±14.0, Z = 10.5 mm`; `#7` / `#8` should confirm whether `V3` extends the PCB depth or uses deep recessed rear USB-C cable tunnels.
