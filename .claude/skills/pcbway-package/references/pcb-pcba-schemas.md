# PCB & PCBA Submission Schemas (Fusion Electronics → PCBWay)

Reference for `01-pcb-pcba/` packaging of the UWU-terminal **Single Motherboard** (4-layer FR-4, 1.6 mm, ENIG, matte-black soldermask, 90 Ω USB 2.0 diff pairs).

## 1. Gerber (RS-274X) & Excellon Drill Layer Map

Export **Gerber RS-274X** (embedded apertures, positive image on all layers — keep "Negative image" unchecked in Fusion Electronics CAM Processor). Set board origin `(0,0)` at the **bottom-left corner** of the outline so Gerbers, drills, and CPL share identical coordinates.

Zip all layer files plus `FAB-NOTES.txt` into a single **flat** archive `uwu-mobo-<rev>-gerbers.zip` (zero nested directories).

| Layer | Required | PCBWay Extension | Fusion Electronics Source Layers |
|---|:---:|---|---|
| Top Copper (L1 — Signal/USB) | Yes | `.GTL` | `1 Top`, `17 Pads`, `18 Vias` |
| Inner Layer 2 (L2 — Solid GND) | Yes | `.GL2` | `2 Route2`, `17 Pads`, `18 Vias` |
| Inner Layer 3 (L3 — Power/Signal) | Yes | `.GL3` | `15 Route15`, `17 Pads`, `18 Vias` |
| Bottom Copper (L4 — Signal/GND) | Yes | `.GBL` | `16 Bottom`, `17 Pads`, `18 Vias` |
| Top Solder Mask | Yes | `.GTS` | `29 tStop` |
| Bottom Solder Mask | Yes | `.GBS` | `30 bStop` |
| Top Silkscreen | Yes | `.GTO` | `21 tPlace`, `25 tNames` |
| Bottom Silkscreen | Yes | `.GBO` | `22 bPlace`, `26 bNames` |
| Top Solder Paste (SMT Stencil) | Yes | `.GTP` | `31 tCream` |
| Bottom Solder Paste | If bottom SMT | `.GBP` | `32 bCream` *(omit for single-sided SMT)* |
| Board Outline & Cutouts | Yes | `.GKO` (or `.GM1`) | `20 Dimension` **+** `46 Milling` *(USB-C shield slots + reverse-mount `SK6812MINI-E` cutouts)* |
| Plated Drill (PTH) | Yes | `.DRL` or `.TXT` / `.XLN` | `44 Drills` (Excellon 2:4 / 2:5 or metric 3:3, leading zero suppression) |
| Non-Plated Drill (NPTH) | If present | `*-NPTH.DRL` / `.TXT` | `45 Holes` *(keep copper-free to avoid PTH/NPTH EQs)* |

### Fusion Electronics CAM Export Sequence

1. Load official PCBWay DRC rules (`pcbway/PCBWay-Design-Rules` `.dru`) and resolve all errors.
2. Open `Manufacturing` → **CAM Processor** → load `example_4_layer.cam`.
3. Confirm RS-274X output, positive polarity on mask layers, `.GL2`/`.GL3` inner layers, `20 Dimension` + `46 Milling` combined into Profile (`.GKO`), and separate Excellon PTH/NPTH drill files.
4. Upload the finished flat ZIP to PCBWay's Online Gerber Viewer to visually confirm outline, slots, drill alignment, and silkscreen clearances.

## 2. Fine-Pitch `FH35C-45S-0.3SHW(50)` & QFN/WSON Pre-Flight Checks

The `0.3 mm` pitch 45-pin `Hirose FH35C-45S-0.3SHW(50)` display FPC connector and `LM27762` 12-WSON drive PCBWay fab/stencil precision:

- **Surface finish:** Specify **ENIG (2U" gold)**; omit Lead-Free HASL to preserve pad coplanarity across the 0.3 mm staggered pads and QFN/WSON thermal slugs.
- **Solder mask web:** Verify solder mask sliver clearance meets PCBWay's minimum (`≥0.08 mm` matte-black mask dam) or use gang-opened mask window per Hirose datasheet recommended land pattern (`FH35C-45S-0.3SHW(50)`) to avoid mask-bridge EQs.
- **Stencil paste aperture (`.GTP`):** Confirm `tCream` stencil aperture matches Hirose's recommended reduction (typically 80–90% area / slight width reduction on staggered 0.3 mm leads) and request a **0.10 mm (4 mil) electropolished laser-cut stencil** in `FAB-NOTES.txt`.
- **Thermal pad paste:** Window-pane (50–70% paste coverage) thermal center pads on `USB2514B` (QFN-36), `CP2102N` (QFN-28), `MAX98357A` (TQFN-16), and `LM27762` (12-WSON) to prevent solder voiding and part float.

## 3. Bill of Materials (BOM) Schema

Export `.xlsx` (preferred) or `.csv` directly into `01-pcb-pcba/` (`uwu-mobo-<rev>-BOM.xlsx` or `.csv`). Never submit a PDF BOM.

| Column Header | Required | Rules & UWU-terminal Conventions |
|---|:---:|---|
| `Line #` | Yes | Sequential integer (`1, 2, 3...`). |
| `Designator` | Yes | Comma-separated (`R1, R2, R5`). Must match silkscreen and CPL character-for-character. |
| `Qty` | Yes | Exact count of designators on that row. |
| `Manufacturer` | Yes | Tier-1 vendor per `hardware/BOM.md` (`Espressif`, `Microchip`, `Texas Instruments`, `Silicon Labs`, `Analog Devices`, `STMicroelectronics`, `Hirose`, `Yageo`, `Murata`). |
| `MPN` | Yes | Exact Manufacturer Part Number (e.g., `ESP32-S3-WROOM-1-N16R8`, `USB2514B-AEZC`, `CP2102N-A02-GQFN28`, `LM27762DSSR`, `FH35C-45S-0.3SHW(50)`). |
| `Description` | Yes | Passives must state **Value + Tolerance + Voltage + Dielectric** (e.g., `100nF 10% 16V X7R 0603`). |
| `Package` | Yes | Standard footprint (`0603`, `QFN-36`, `QFN-28`, `TQFN-16`, `12-WSON`, `SOT-23-6`, `SOT-23-5`, `SMD-3225`). |
| `Type` | Yes | `SMT`, `THT`, or `Hybrid` (USB-C 16-pin receptacles with TH shield tabs = `Hybrid`). |
| `Supplier` | Recommended | `DigiKey`, `Mouser`, or `LCSC`. |
| `Supplier PN` | Recommended | Exact distributor SKU verified in stock to prevent turnkey sourcing delays. |
| `Remarks` | Recommended | Flag unpopulated parts **`DNP`** (`Recovery Pads` `GND`/`EN`/`GPIO0`, optional headers). State approved alternates (`Alt: TLV75533PDBVR`, `Alt: Molex 502598-4591`) and `"No substitutions without approval"` on Tier-1 silicon. |

## 4. Pick-and-Place / Centroid (CPL) Schema

Export from `Manufacturing` → **CAM Processor** → `Assembly` → **Pick and Place** with **Output Type = `CSV`** and **Include Headers** checked. Merge Top/Bottom into one `uwu-mobo-<rev>-CPL.csv` with explicit `Layer` values. Omit THT-only and `DNP` rows.

| Column Header | Format |
|---|---|
| `Designator` | Exact match to BOM SMT/Hybrid designators and silkscreen (`U1`, `R12`, `D1`). |
| `Mid X` | Geometric component center X in **mm** relative to board origin `(0,0)`. |
| `Mid Y` | Geometric component center Y in **mm** relative to board origin `(0,0)`. |
| `Layer` | `Top` or `Bottom`. |
| `Rotation` | Degrees `0`–`360` CCW relative to footprint zero-orientation. |

## 5. Assembly / Polarity Drawing Checklist (`Assembly-Top.pdf`, `Assembly-Bottom.pdf`)

Export vector PDFs showing board outline, part courtyards, legible reference designators, and explicit polarity/Pin-1 markers for every polarized device:

- **IC Pin-1 dots/chamfers:** `USB2514B` (QFN-36), `CP2102N` (QFN-28), `MAX98357A` (TQFN-16), `LM27762` (12-WSON), `TPS562201`, `TPS2553` (×2), `USBLC6-2SC6` (×2), `SN74LV1T34`.
- **FPC connector orientation:** Explicit Pin 1 vs Pin 45 marker on `FH35C-45S-0.3SHW(50)`.
- **Addressable LEDs:** Cathode/Pin-1 chamfer on all 6× `SK6812MINI-E` plus explicit **"REVERSE-MOUNT / BOTTOM-EMITTING THROUGH CUTOUT"** callout.
- **Bulk capacitor:** Positive (`+`) terminal on `470 µF` 10V audio reservoir capacitor.
- **DNP shading:** Explicitly cross-hatch and label `DNP` on bench-only `Recovery Pads` (`GND`, `EN`, `GPIO0`) and any unpopulated footprints.

## 6. `FAB-NOTES.txt` Template

Place an identical copy inside `01-pcb-pcba/FAB-NOTES.txt` and inside `uwu-mobo-<rev>-gerbers.zip`:

```text
UWU-TERMINAL SINGLE MOTHERBOARD — FABRICATION & ASSEMBLY NOTES
Revision: <rev>

1. BOARD STACKUP & DIMENSIONS
   - Layers: 4-Layer FR-4 (TG150+)
   - Finished Thickness: 1.6 mm (+/-10%)
   - Stackup: L1 (Top Signal/USB) / L2 (Solid GND) / L3 (Power/Signal) / L4 (Bottom Signal/GND)
   - Copper Weight: 1 oz outer layers, 0.5 oz (or 1 oz) inner layers

2. CONTROLLED IMPEDANCE
   - 90 Ohm (+/-10%) differential impedance on L1 USB 2.0 D+/D- pairs referenced to L2 GND.
   - PCBWay CAM is authorized to adjust USB diff trace width/gap slightly per production prepreg stackup to hit 90 Ohm +/-10%.

3. SURFACE FINISH, MASK & SILKSCREEN
   - Surface Finish: ENIG (2U" Gold), Lead-Free RoHS — DO NOT SUBSTITUTE HASL (0.3 mm pitch FPC & WSON/QFN coplanarity required).
   - Solder Mask: Matte Black (top & bottom).
   - Silkscreen: White (top & bottom).
   - Order Number: Remove PCBWay order number (or place on Bottom silkscreen outside ESP32-S3 antenna keepout).

4. SMT ASSEMBLY & STENCIL
   - Stencil: 0.10 mm (4 mil) electropolished laser-cut stainless stencil for 0.3 mm pitch Hirose FH35C-45S-0.3SHW(50) and 12-WSON/QFN parts.
   - Polarity: Follow Assembly-Top.pdf / Assembly-Bottom.pdf for Pin-1 markers and reverse-mount SK6812MINI-E orientation.
   - DNP: Do not populate parts marked DNP in BOM (internal GND/EN/GPIO0 Recovery Pads).
   - Sourcing: Tier-1 silicon MPNs — NO substitutions without written engineering approval.

5. QUALITY & TESTING
   - Fabrication: IPC-A-600 Class 2, 100% electrical flying-probe test.
   - Assembly: IPC-A-610 Class 2, lead-free RoHS reflow.
```
