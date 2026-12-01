# 2×1 OwO Pad & Docked System — Component-Level Blender Models (`ADR-0011`)

Modular, 1:1 millimeter-exact Blender `5.2.1 LTS` (Cycles Metal GPU) models for the locked **`ADR-0011`** **`2×1` Smooth-Top OwO Pad** (`78.0 × 40.0 × 20.0 mm`, `28.80 mm` to XDA PBT keycaps) and the combined **`78.0 × 107.0 × 50.0 mm`** docked **`OwO Terminal S1-Audio (V3)` + `OwO Pad`** monolith.

Every single mechanical part, switch, hot-swap socket, active IC, crystal, connector, LED, and `0603`/`0805` passive is an independent, verbose plain-English named Blender mesh object organized into clean collections — enabling zero-overlap Pad IC-level blowouts, full docked system blowouts, direct Fusion 360 `.obj`/`.stl`/`.glb`/`.step` mesh overrides, and component-level `.glb` exports.

---

## Rendered Views

### 1. Assembled `2×1` OwO Pad Hero (`78.0 × 40.0 × 20.0 mm`)
![Assembled 2x1 OwO Pad Hero](./01-pad-assembled-hero.png)

### 2. Full `2×1` OwO Pad Mechanical + PCB Component Blowout (`67` Individual Objects)
![Full 2x1 OwO Pad Blowout](./02-pad-full-blowout.png)

### 3. `72.0 × 34.5 mm` 4-Layer ENIG PCB IC-Level Macro Blowout (`Z = 7.30–8.90 mm`)
Shows every individual silicon package (`RP2040`, `GD25Q16ESIGR` 208-mil SOP-8, `TPS2116DRLR` SOT-583, `TS3USB221ARSER` UQFN-10, `TPS7A2033PDBVR`, `2× USBLC6-2SC6`, `SN74LV1T34DBVR`), `Abracon 12 MHz` crystal, `GCT USB4105` (`X = -27.5, Z = 10.0 mm`), `Mill-Max 399-10-104-10-008000` flat gold targets (`Z_pogo = 11.44 mm`), `3×` underside `Kailh CPG151101S11` hot-swap sockets, `7×` dual-side `SK6812MINI-E` (`3` bottom `+Z` per-key + `4` top `-Z` underglow), and `23×` individual `0603`/`0805` passives.

![OwO Pad PCB IC-Level Blowout](./03-pad-pcb-ic-blowout.png)

### 4. Combined Docked System Assembled (`78.0 × 107.0 × 50.0 mm` · `0.00 mm` Coplanar Light-Bar Step)
![Combined Docked OwO Terminal V3 and OwO Pad](./04-docked-system-assembled.png)

### 5. Combined Docked System Full Blowout (`79` Components Across Terminal V3 + OwO Pad)
![Combined Docked System Full Blowout](./05-docked-system-blowout.png)

---

## Locked `ADR-0011` Verified Datums & Component Manifest

Machine-readable manifest of all **`67`** individual `OwO Pad` objects (vertex counts, material slots, BOM MPNs, and world-space millimeter bounding boxes): [`component_manifest.json`](./component_manifest.json).

| Datum / Feature | Verified Value | Collection / Object |
|---|---|---|
| **Pad Shell Envelope** | `78.0 × 40.0 × 20.0 mm` (`Z = 6.70–20.00 mm`, `59.0 × 19.6 mm` key well) | `Enclosure_And_Plate / OwO_Pad_Aluminum_Top_Shell` |
| **XDA PBT Keycap Height** | `28.80 mm` (`ADR-0011` lock: `28.6–29.0 mm`, `Y_keys = -22.50 mm`) | `Keycaps_And_Switches / Keycap_Left, _Center, _Right` |
| **Baseline MX Switches** | `3× Cherry MX2A-G1NW` (distinct bottom nylon, clear PC top, tactile stem, gold pins) | `Keycaps_And_Switches / Cherry_MX2A_G1NW_Switch_01..03` |
| **Coplanar Plinth & Light Bar** | Silicone `0.00–1.00 mm` → Brass `1.00–4.50 mm` → Smoky PC **`4.50–6.70 mm`** (`0.00 mm` step) | `Plinth_And_Light_Bar / OwO_Pad_Diffuser_Rim_Polycarbonate` |
| **Co-Leveled Pad PCB** | `72.0 × 34.5 × 1.60 mm` at **`Z = 7.30–8.90 mm`** (matches Terminal V3) | `Pad_PCB / OwO_Pad_Main_PCB_FR4_ENIG` |
| **Shifted Rear USB-C** | `X = -27.50 mm, Z = 10.00 mm` (`+2.12 mm` solid aluminum web to left magnet channel) | `Pad_Connectors_And_Sockets / GCT_USB4105_Standalone_USBC_Receptacle` |
| **Co-Lowered Pogo Targets** | `Z_pogo = 11.44 mm` (`Mill-Max 399-10-104-10-008000`, `#1940` flat gold faces) | `Pad_Connectors_And_Sockets / Mill_Max_399_Flat_Pogo_Target_Header` |
| **Dual-Side RGB Chain** | `7× SK6812MINI-E` (`3×` `BOTTOM / +Z` per-key + `4×` `TOP / -Z` underglow) | `Pad_LEDs_And_Passives / SK6812MINI_E_*` |
| **Docked System Footprint** | **`78.0 × 107.0 × 50.0 mm`** (`Y ∈ [-40.0, +67.0]`, `0.00 mm` coplanar step) | `OwO_Docked_System` (`OwO_Pad` + `OwO_Terminal_V3`) |

---

## Reproducing Tests, Renders & Fusion 360 Overrides

Run automated Blender geometry, datum, zero-overlap blowout, `.obj` Fusion override, and `.glb` export tests:

```bash
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --python-exit-code 1 --python hardware/blender/owo-pad/test_owo_pad_and_docked_scene.py
```

Regenerate all 5 Metal Cycles views, `component_manifest.json`, and component-level `.glb` exports (`hardware/blender/owo-pad/exports/owo_pad_components.glb` & `hardware/blender/docked/exports/owo_docked_system_components.glb`):

```bash
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --python-exit-code 1 --python hardware/blender/owo-pad/render_pad_views.py -- --samples 48
```

Override any procedural component with a real Fusion 360 `.glb`, `.obj`, `.stl`, or `.step` export dropped into `hardware/mcad/exports/<ComponentName>.<ext>`:

```bash
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --python-exit-code 1 --python hardware/blender/owo-pad/render_pad_views.py -- --fusion-dir hardware/mcad/exports --samples 48
```
