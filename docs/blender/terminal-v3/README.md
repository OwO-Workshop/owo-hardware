# OwO Terminal S1-Audio (`V3`) — Component-Level Blender Verification & PCB IC Blowout

Headless Blender `5.2.1 LTS` (Cycles Metal GPU) 1:1 millimeter build system for **`OwO Terminal S1-Audio (V3)`** (`78.0 × 67.0 × 50.0 mm`, [`ADR-0011`](../../adr/0011-v3-rear-audio-s1-and-p0-hardware-locks.md) + [`ADR-0012`](../../adr/0012-5pin-resistive-pogo-dock-id.md)) with **78 individual, verbose plain-English named Blender mesh objects** (`RULE-029`), laser-marked schematic reference designators (`U1`–`U14`, `Q1`–`Q2`, `L1`, `Y1`, `J1`–`J5`, `LED1`–`LED6`, `C1`–`C19`, `R1`–`R8`) visibly embossed onto the top face of all 56 populated PCB parts, zero merged monolith blobs, full chassis + PCB IC-level blowout modes, a CAD-to-Blender override hook (`docs/mfg-prep/08-blender-cad-verification-bridge.md`), and a clean component-level `.glb` + `components_manifest.json` export for interactive 3D inspection.

## Showcase Renders

| Plate | View | Key Verification Coverage |
|---|---|---|
| [`01_assembled_hero.png`](./01_assembled_hero.png) | Assembled Front 3/4 | `78.0 × 67.0 × 50.0 mm` silhouette, `20.0 mm` front dock wall, continuous `35.0°` Path B stepped AMOLED ramp, `6×` flank ribs, coplanar `Z = 4.5–6.7 mm` smoky PC light bar, 5-pin `Mill-Max 829-22-005` (`12.70 mm` W, `Z_pogo = 11.44 mm`, `ADR-0012`) |
| [`02_xray_cutaway.png`](./02_xray_cutaway.png) | Translucent X-Ray Cutaway | Internal clearance of factory-sealed `Same Sky CES-693118-34L200` (`69.6 × 31.0 × 17.9 mm`), `1.0 mm` Poron/EPDM gasket flush against the `1.5 mm` local rear web, curved 45-pin Kapton FPC into `Hirose FH35C`, bottom-loaded captive `Ø8×3 mm` N52 magnets + `1018` steel keeper clearing PCB top, and populated `70.0 × 48.0 mm` motherboard |
| [`03_full_chassis_and_ic_blowout.png`](./03_full_chassis_and_ic_blowout.png) | Full Chassis + IC Blowout | All **78 individual BOM objects** separated cleanly with zero 3D AABB overlaps — including brass base `-X` RF & pogo-tail relief pockets, rear audio stack, 5-layer display stack, dock magnet stack, and lifted board silicon |
| [`04_pcb_ic_level_blowout.png`](./04_pcb_ic_level_blowout.png) | PCB IC-Level Blowout | Bare `70.0 × 48.0 × 1.60 mm` 4-layer ENIG motherboard (`Z = 7.30–8.90 mm`) with all 56 populated PCB parts exploded cleanly off the board and visibly laser-marked with canonical schematic reference designators (`U1`, `U2`, `J3`, `L1`, `Y1`, `R1`–`R8`, `C1`–`C19`, `LED1`–`LED6`) |
| [`05_rear_grille_and_usbc.png`](./05_rear_grille_and_usbc.png) | Rear Micro-Dot Grille & USB-C | Sleek rear CNC micro-dot speaker grille (`X ∈ [-24, +24]`, `Z ∈ [18.5, 38.5]`, `Ø1.5 mm` staggered hex pitch `2.2 mm`, `1.5 mm` local rear web) centered cleanly above `2×` recessed `GCT USB4105-GF-A` USB-C cutouts (`X = ±14.0, Z = 10.5 mm`) |

![Assembled Hero](./01_assembled_hero.png)
![X-Ray Cutaway](./02_xray_cutaway.png)
![Full Chassis and IC Blowout](./03_full_chassis_and_ic_blowout.png)
![PCB IC-Level Blowout](./04_pcb_ic_level_blowout.png)
![Rear Micro-Dot Grille and USB-C](./05_rear_grille_and_usbc.png)

## Collection & Component Manifest

- Inspector JSON manifest (alongside `.glb` for Master Artifact 3D Inspector): [`hardware/blender/terminal-v3/exports/components_manifest.json`](../../../hardware/blender/terminal-v3/exports/components_manifest.json)
- Docs copy of inspector JSON manifest: [`components_manifest.json`](./components_manifest.json)
- Human-readable BOM cross-reference table: [`component_manifest.md`](./component_manifest.md)
- Component-level binary `.glb` export: [`hardware/blender/terminal-v3/exports/owo_terminal_v3_components.glb`](../../../hardware/blender/terminal-v3/exports/owo_terminal_v3_components.glb)

All 78 individual named mesh objects live under root collection `OwO_Terminal_V3`:
- `Enclosure` (1): `CNC_Aluminum_Top_Shell` (`MECH1`)
- `Display_Assembly` (5): Cover glass (`DISP1`), `3M 9495LE` VHB gasket (`DISP2`), bare `BOE B024JMV` AMOLED panel (`DISP3`), `0.45 mm` Poron cushion (`DISP4`), 45-pin FPC flex tail (`DISP5`)
- `Rear_Audio_Assembly` (3): `Same_Sky_CES_693118_Rear_Speaker_Module` (`SPK1`), `1.0 mm` Poron/EPDM gasket (`GSK1`), `JST-GH` wire harness (`W1`)
- `Dock_Magnet_Assembly` (3): `2× Ø8×3 mm` N52 magnets (`MAG1`, `MAG2`) + `1.00 mm` `1018` steel bolted L-flange keeper (`MECH2`)
- `Plinth_And_Light_Bar` (3): `Smoky_Polycarbonate_Diffuser_Rim` (`MECH3`), `CNC_Brass_Weighted_Base` (`MECH4`), `Recessed_Silicone_Desk_Foot_Pad` (`MECH5`)
- `Fasteners` (6): `4×` M2.5×8 base Torx CSK (`SCR1`–`SCR4`) + `2×` M2×4 keeper Torx cheese-head screws (`SCR5`–`SCR6`)
- `Motherboard_PCB` (1): `Terminal_Motherboard_Four_Layer_PCB` (`PCB1`, `70.0 × 48.0 × 1.60 mm`, `Z = 7.30–8.90 mm`, `-X` `9.5 × 23.0 mm` RF keepout)
- `Motherboard_ICs_And_Silicon` (18): `ESP32-S3-WROOM-1-N16R8` (`U1`), `USB2514B-AEZC` / `USB2514BI-AEZG` (`U2`), `CP2102N-A02-GQFN24R` (`U3`), `MAX98357AETE+T` (`U4`), `LM27762DSSR` (`U5`), `TPS562201DDCR` (`U6`), `3× TPS2553DBVR` (`U7`–`U9`), `3× USBLC6-2SC6` (`U10`–`U12`), `TPS7A2033PDBVR` (`U13`), `SN74LV1T34DBVR` (`U14`), `2× MMBT3904LT1G` (`Q1`–`Q2`, `ADR-0012` Hall sensor & inverter removed), `TDK SPM4020T-3R3M-LR` (`L1`), `Abracon 24 MHz` crystal (`Y1`)
- `Motherboard_Connectors` (5): `2× GCT USB4105-GF-A` (`J1`–`J2`), 5-pin `Mill-Max 829-22-005-20-001101` (`J3`, `ADR-0012`), `Hirose FH35C-45S-0.3SHW(50)` (`J4`), right-angle `JST SM02B-GHS-TB` (`J5`)
- `Motherboard_LEDs_And_Passives` (33): `6× SK6812MINI-E` (`LED1`–`LED6`), `2× 22 µF 0805` audio bulk MLCCs (`C1`–`C2`), `17×` local IC bulk/bypass capacitors (`C3`–`C19`), and `8×` `0603` bias/CC/`POGO_DOCK_ID` resistors (`R1`–`R8`)

## CAD-to-Blender Import Hook (`ADR-0014`)

Drop exported `build123d` or KiCad 10 `.glb`, `.gltf`, `.usdz`, `.usd`, `.obj`, `.stl`, or `.step` component meshes named `<Exact_Blender_Object_Name>.<ext>` into `hardware/mcad/exports/terminal-v3/` (or pass `--cad-dir <path>` and optional `--step-converter <cmd>`). `cad_import_bridge.py` substitutes matching components automatically into their exact collections, relocates origin-centered CAD exports onto their assembly datums, and logs `cad_import` vs `procedural` per part in `components_manifest.json`.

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

Anchoring the locked `70.0 × 48.0 mm` PCB front edge at `Y = 6.0 mm` for direct-solder 5-pin `Mill-Max 829-22-005` mating (`Y = 0.0 mm`, `Z_pogo = 11.44 mm`) puts the PCB rear edge at `Y = 54.0 mm` inside the `67.0 mm` deep `V3` shell (`10.5 mm` ahead of the `Y = 64.5 mm` inner rear wall). This model keeps the locked `70.0 × 48.0 mm` PCB outline exact and keeps the rear `GCT USB4105-GF-A` ports aligned at `X = ±14.0, Z = 10.5 mm`; `#7` / `#8` should confirm whether `V3` extends the PCB depth or uses deep recessed rear USB-C cable tunnels.
