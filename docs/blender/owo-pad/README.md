# 2×1 OwO Pad & Docked System — Component-Level Blender Models (`ADR-0011` + `ADR-0012`)

Modular, 1:1 millimeter-exact Blender `5.2.1 LTS` (Cycles Metal GPU) models for the locked **`ADR-0011` / `ADR-0012`** **`2×1` Smooth-Top OwO Pad** (`78.0 × 40.0 × 20.0 mm`, `28.80 mm` to XDA PBT keycaps, **5-pin Magnetic Pogo Dock** `5V / D- / D+ / GND / POGO_DOCK_ID`, no Hall trigger magnet) and the combined **`78.0 × 107.0 × 50.0 mm`** docked **`OwO Terminal S1-Audio (V3)` + `OwO Pad`** monolith.

Every single mechanical part, switch, hot-swap socket, active IC, crystal, connector, LED, and `0603`/`0805` passive is an independent, verbose plain-English named Blender mesh object (`80` OwO Pad components; `93` docked system components) with **visibly laser-marked schematic reference designators** (`U1`–`U8`, `J1`–`J2`, `Y1`, `SW1`–`SW3`, `LED1`–`LED7`, `R1`–`R14`, `C1`–`C23`) — enabling zero-overlap Pad IC-level blowouts, full docked system blowouts, direct `build123d` / KiCad 10 `.obj`/`.stl`/`.glb`/`.step` mesh overrides, and live 3D Inspector `.glb` + `components_manifest.json` integration.

---

## Rendered Views

### 1. Assembled `2×1` OwO Pad Hero (`78.0 × 40.0 × 20.0 mm`)
![Assembled 2x1 OwO Pad Hero](./01-pad-assembled-hero.png)

### 2. Full `2×1` OwO Pad Mechanical + PCB Component Blowout (`80` Individual Objects)
![Full 2x1 OwO Pad Blowout](./02-pad-full-blowout.png)

### 3. `72.0 × 34.5 mm` 4-Layer Matte Black + ENIG `2U"` PCB IC-Level Macro Blowout (`Z = 7.30–8.90 mm`)
Shows every individual laser-marked silicon package (`U1` `RP2040`, `U2` `GD25Q16ESIGR` 208-mil SOP-8, `U3` `TPS2116DRLR` SOT-583, `U4` `TS3USB221ARSER` UQFN-10, `U5` `TPS7A2033PDBVR`, `U6`/`U7` `USBLC6-2SC6`, `U8` `SN74LV1T34DBVR`), `Y1` `Abracon 12 MHz` crystal, `J1` `GCT USB4105` (`X = -27.5, Z = 10.0 mm`), `J2` **5-pin `Mill-Max 399-10-105-10-008000`** flat gold targets (`Z_pogo = 11.44 mm`), `SW1`–`SW3` underside `Kailh CPG151101S11` hot-swap sockets, `LED1`–`LED7` dual-side `SK6812MINI-E` (`3` bottom `+Z` per-key + `4` top `-Z` underglow), and all `37` individual `0603`/`0805` passives (`R1`–`R14`, `C1`–`C23`).

![OwO Pad PCB IC-Level Blowout](./03-pad-pcb-ic-blowout.png)

### 4. Combined Docked System Assembled (`78.0 × 107.0 × 50.0 mm` · `0.00 mm` Coplanar Light-Bar Step)
![Combined Docked OwO Terminal V3 and OwO Pad](./04-docked-system-assembled.png)

### 5. Combined Docked System Full Blowout (`93` Components Across Terminal V3 + OwO Pad)
![Combined Docked System Full Blowout](./05-docked-system-blowout.png)

---

## Locked `ADR-0011` / `ADR-0012` Verified Datums & Inspector Manifests

Machine-readable manifests (`{object_name, designator, verbose_name, mpn, value_or_spec, subsystem, category, ...}`) synced 1:1 with the exported `.glb` files for the Master Artifact 3D Inspector:
- OwO Pad manifest (`80` components): [`hardware/blender/owo-pad/exports/components_manifest.json`](../../../hardware/blender/owo-pad/exports/components_manifest.json) (mirrored at [`component_manifest.json`](./component_manifest.json))
- Docked System manifest (`93` components): [`hardware/blender/docked/exports/components_manifest.json`](../../../hardware/blender/docked/exports/components_manifest.json)

| Datum / Feature | Verified Value | Collection / Object |
|---|---|---|
| **Pad Shell Envelope** | `78.0 × 40.0 × 20.0 mm` (`Z = 6.70–20.00 mm`, `59.0 × 19.6 mm` key well) | `Enclosure_And_Plate / OwO_Pad_Aluminum_Top_Shell` |
| **XDA PBT Keycap Height** | `28.80 mm` (`ADR-0011` lock: `28.6–29.0 mm`, `Y_keys = -22.50 mm`) | `Keycaps_And_Switches / Keycap_Left, _Center, _Right` |
| **Baseline MX Switches** | `3× Cherry MX2A-G1NW` (distinct bottom nylon, clear PC top, tactile stem, gold pins) | `Keycaps_And_Switches / Cherry_MX2A_G1NW_Switch_01..03` |
| **Coplanar Plinth & Light Bar** | Silicone `0.00–1.00 mm` → Brass `1.00–4.50 mm` → Smoky PC **`4.50–6.70 mm`** (`0.00 mm` step) | `Plinth_And_Light_Bar / OwO_Pad_Diffuser_Rim_Polycarbonate` |
| **Co-Leveled Pad PCB** | `72.0 × 34.5 × 1.60 mm` **Matte Black LPI + ENIG `2U"` + White Silk** at **`Z = 7.30–8.90 mm`** (matches Terminal V3) | `Pad_PCB / OwO_Pad_Main_PCB_FR4_ENIG` (`PCB1`) |
| **Shifted Rear USB-C** | `X = -27.50 mm, Z = 10.00 mm` (`+2.12 mm` solid aluminum web to left magnet channel) | `Pad_Connectors_And_Sockets / GCT_USB4105_Standalone_USBC_Receptacle` (`J1`) |
| **5-Pin Pogo Dock (`ADR-0012`)** | `Z_pogo = 11.44 mm` (`Mill-Max 399-10-105-10-008000`, 5× `#1940` flat gold targets; Hall trigger magnet removed) | `Pad_Connectors_And_Sockets / Mill_Max_399_Flat_Pogo_Target_Header` (`J2`) |
| **Dock Magnets & Keeper** | `2× Ø8.0 × 3.0 mm` N52 (`X = ±16.50, Z = 14.80 mm`) + `1.00 mm` `1018` steel keeper (`16.6 mm` pogo notch) | `Dock_Magnet_Assembly / Dock_Alignment_Magnet_*`, `Dock_Steel_Flux_Keeper_Plate_1018` |
| **Dual-Side RGB Chain** | `7× SK6812MINI-E` (`LED1`–`LED3` `BOTTOM / +Z` per-key + `LED4`–`LED7` `TOP / -Z` underglow) | `Pad_LEDs_And_Passives / SK6812MINI_E_*` |
| **Docked System Footprint** | **`78.0 × 107.0 × 50.0 mm`** (`Y ∈ [-40.0, +67.0]`, `0.00 mm` coplanar step) | `OwO_Docked_System` (`OwO_Pad` + `OwO_Terminal_V3`) |

---

## Reproducing Tests, Renders & CAD (`build123d` / KiCad 10) Overrides

Run automated Blender verification suite (7 tests: component naming & `ADR-0011`/`ADR-0012` datums, unique PCB designators & manifest schema, zero assembled-state internal collisions, zero blowout overlaps, docked coplanar alignment + Matte Black ENIG PCB/plate material lock, multi-body & world-space CAD `.obj`/`.step` bridge via `cad_import_bridge.py`, and `.glb` export):

```bash
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --python-exit-code 1 --python hardware/blender/owo-pad/test_owo_pad_and_docked_scene.py
```

Regenerate all 5 Metal Cycles views, component-level `.glb` exports, and `components_manifest.json` files:

```bash
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --python-exit-code 1 --python hardware/blender/owo-pad/render_pad_views.py -- --samples 48 --export-assets
```

Override any procedural component with a real `build123d` / KiCad 10 `.glb`, `.obj`, `.stl`, or `.step` export dropped into `hardware/mcad/exports/<ComponentName>.<ext>` (supports both verbose names and `mfg-prep/08` §3.1 `PAD_*`/`TERM_*` aliases):

```bash
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --python-exit-code 1 --python hardware/blender/owo-pad/render_pad_views.py -- --cad-dir hardware/mcad/exports --samples 48
```
