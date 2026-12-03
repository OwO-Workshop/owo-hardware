# PCB & PCBA Submission Schemas (KiCad 10 `kicad-cli` → PCBWay)

Reference for `01-pcb-pcba/` packaging of the **OwO Terminal `S1-Audio (V3)` Single Motherboard** (`70.0 × 48.0 × 1.6 mm`, `Z = 7.30–8.90 mm`) and **`OwO Pad` PCB** (`72.0 × 34.5 × 1.6 mm`, `Z = 7.30–8.90 mm`) — both 4-layer FR-4 `TG150+`, `1.6 mm`, `90 Ω` USB 2.0 diff pairs — plus the matching **`OwO Pad` `1.5 mm` 2-layer FR-4 switch plate**, all authored in **KiCad 10** (`ADR-0014`) and locked per **`ADR-0011`** to **Black & Gold PCB finish**: **Matte Black LPI solder mask + ENIG `2U"` immersion gold + White silkscreen** (with optional DRC-safe exposed-ENIG gold branding accents).

## 1. Gerber (RS-274X) & Excellon Drill Layer Map

Export **Gerber RS-274X** via `kicad-cli pcb export gerbers --use-drill-file-origin` (or a committed `.kicad_jobset` using Protel filename extensions, positive polarity on all layers, and board origin `(0,0)` at the **bottom-left corner** of `Edge.Cuts` so Gerbers, drills, and CPL share identical coordinates).

Zip all layer files plus `FAB-NOTES.txt` into a single **flat** archive `owo-mobo-<rev>-gerbers.zip` (or `owo-pad-<rev>-gerbers.zip` — zero nested directories).

| Layer | Required | PCBWay Extension | KiCad 10 Source Layers |
|---|:---:|---|---|
| Top Copper (L1 — Signal/USB) | Yes | `.GTL` | `F.Cu` |
| Inner Layer 2 (L2 — Solid GND) | Yes | `.GL2` | `In1.Cu` |
| Inner Layer 3 (L3 — Power/Signal) | Yes | `.GL3` | `In2.Cu` |
| Bottom Copper (L4 — Signal/GND) | Yes | `.GBL` | `B.Cu` |
| Top Solder Mask | Yes | `.GTS` | `F.Mask` |
| Bottom Solder Mask | Yes | `.GBS` | `B.Mask` |
| Top Silkscreen | Yes | `.GTO` | `F.Silkscreen` |
| Bottom Silkscreen | Yes | `.GBO` | `B.Silkscreen` |
| Top Solder Paste (SMT Stencil) | Yes | `.GTP` | `F.Paste` |
| Bottom Solder Paste | If bottom SMT | `.GBP` | `B.Paste` *(required on `OwO Pad` for dual-side `SK6812MINI-E` & bottom `CPG151101S11`)* |
| Board Outline & Cutouts | Yes | `.GKO` (or `.GM1`) | `Edge.Cuts` *(outer outline + USB-C shield slots + `3.5 × 2.9 mm` reverse-mount `SK6812MINI-E` cutouts)* |
| Plated Drill (PTH) | Yes | `.DRL` or `.TXT` / `.XLN` | `kicad-cli pcb export drill` (`*-PTH.drl`, Excellon mm, drill origin) |
| Non-Plated Drill (NPTH) | If present | `*-NPTH.DRL` / `.TXT` | `kicad-cli pcb export drill` (`*-NPTH.drl`, keep copper-free to avoid PTH/NPTH EQs) |

### KiCad 10 (`kicad-cli`) Headless Export Sequence

1. Run headless ERC & DRC against the locked PCBWay 4-layer `.kicad_dru` rules and confirm zero violations:
   - `kicad-cli sch erc --exit-code-violations --severity-error <board>.kicad_sch`
   - `kicad-cli pcb drc --exit-code-violations --severity-error <board>.kicad_pcb`
2. Verify all **`ADR-0011` / `ADR-0012` P0 PCB rules** before CAM export:
   - **Terminal (`70.0 × 48.0 mm`):** `-X` **`9.5 × 23.0 mm`** 4-layer copper/GND keepout under `ESP32-S3-WROOM-1-N16R8` antenna; **`GPIO35–37` strictly `NC`**; `USB2514B-AEZC` strapped **`CFG_SEL[1:0] = 00`**, **`NON_REM[1:0] = 00`**, `10 kΩ` pull-ups on all 4 `OCS_N`; `CP2102N-A02-GQFN24R` with `33.0 kΩ / 49.9 kΩ` (or `22.1 kΩ / 47.5 kΩ`) `VBUS` divider and `VREGIN = VDD = 3V3_SYS` (`9.1 µF` nom unswitched VBUS `≤ 10 µF`); 3rd `TPS2553DBVR` soft-start feeding `2× 22 µF 10 V 0805` X5R MLCCs on `MAX98357AETE+T` (`0 Ω` `R_GAIN` → `6 dB`); right-angle `JST SM02B-GHS-TB` (`4.25 mm` mated H); `ADR-0012` 5-pin resistive `POGO_DOCK_ID` (`10 kΩ` pull-up + `10 kΩ / 100 nF` RC filter into `ESP32-S3` `GPIO5` ADC enabling Port 4 `TPS2553DBVR` via `POGO_DOCK_POWER_ENABLE` with `10 kΩ` pull-down); co-lowered 5-pin `Mill-Max 829-22-005-20-001101` (`Z_pogo = 10.17 mm` contact centerline / `11.44 mm` insulator top).
   - **OwO Pad (`72.0 × 34.5 mm`):** `GD25Q16ESIGR` **208-mil SOP-8** footprint (matching `Winbond W25Q128JVSIQ` — NOT 150-mil `ETIGR`); **`7×` dual-side `SK6812MINI-E`** (`3` bottom `+Z` per-key + `4` top `-Z` underglow); `GCT USB4105-GF-A` shifted to **`X = -27.5 mm`**; co-lowered 5-pin **`Mill-Max 399-10-105-10-008000`** flat gold target strip (`Z_pogo = 10.17 mm` contact centerline / `11.44 mm` insulator top, Pin 5 `POGO_DOCK_ID` tied to `GND` via `10 kΩ 0603` — NEVER `-009000`!).
3. Run the committed PCBWay **KiCad Jobset** (`kicad-cli jobset run -f pcbway.kicad_jobset <board>.kicad_pro`) or direct CLI commands:
   - `kicad-cli pcb export gerbers --layers "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,F.Paste,B.Paste,Edge.Cuts" --use-drill-file-origin --no-x2 <board>.kicad_pcb` (rename to `.GTL`/`.GL2`/`.GL3`/`.GBL`/`.GTS`/`.GBS`/`.GTO`/`.GBO`/`.GTP`/`.GBP`/`.GKO` if Protel flag not set)
   - `kicad-cli pcb export drill --format excellon --drill-origin plot --excellon-units mm --generate-map <board>.kicad_pcb`
   - `kicad-cli pcb export pos --format csv --units mm --use-drill-file-origin --smd-only <board>.kicad_pcb`
   - `kicad-cli pcb export step --subst-models --drill-origin <board>.kicad_pcb` (for closed-loop `build123d` / Blender BVH clash audit)
4. Bundle Gerber/drill files + `FAB-NOTES.txt` flat into `*-gerbers.zip` and verify in KiCad `gerbview` and PCBWay's Online Gerber Viewer to confirm outline, slots, drill alignment, `-X` antenna keepout, and silkscreen clearances.

## 2. Fine-Pitch `FH35C-45S-0.3SHW(50)` & QFN/WSON Pre-Flight Checks

The `0.3 mm` pitch 45-pin `Hirose FH35C-45S-0.3SHW(50)` display FPC connector, `LM27762DSSR` 12-WSON, and `MAX98357AETE+T` TQFN-16 drive PCBWay fab/stencil precision:

- **Surface finish:** Specify **ENIG (`2U"` gold)**; omit Lead-Free HASL to preserve pad coplanarity across the `0.3 mm` staggered pads and QFN/WSON thermal slugs.
- **Solder mask web:** Verify solder mask sliver clearance meets PCBWay's minimum for matte-black LPI (`≥0.127 mm` / `5 mil` matte-black mask dam per `docs/mfg-prep/04-pcb-stackup-and-pcba-dfm.md` & `docs/research/pcb-routing-best-practices.md`) or use gang-opened mask window per Hirose datasheet recommended land pattern (`FH35C-45S-0.3SHW(50)`) and `0.40 mm`-pitch ICs (`RP2040`, `TS3USB221ARSER`) to avoid mask-bridge EQs.
- **Stencil paste aperture (`.GTP`):** Confirm `F.Paste` stencil aperture matches Hirose's recommended reduction (80–90% area on staggered `0.3 mm` leads) and request a **`0.10 mm` (`4 mil`) electropolished laser-cut stencil** in `FAB-NOTES.txt`.
- **Thermal pad paste:** Window-pane (`50–70%` paste coverage) thermal center pads on `USB2514B-AEZC` (QFN-36), `CP2102N-A02-GQFN24R` (QFN-24), `MAX98357AETE+T` (TQFN-16), `LM27762DSSR` (12-WSON), and `RP2040` (QFN-56) to prevent solder voiding and part float.

## 3. Bill of Materials (BOM) Schema

Export `.xlsx` (preferred) or `.csv` directly into `01-pcb-pcba/` (`owo-mobo-<rev>-BOM.xlsx` / `owo-pad-<rev>-BOM.xlsx`). Never submit a PDF BOM.

| Column Header | Required | Rules & OwO (`ADR-0011`) Conventions |
|---|:---:|---|
| `Line #` | Yes | Sequential integer (`1, 2, 3...`). |
| `Designator` | Yes | Comma-separated (`R1, R2, R5`). Must match silkscreen and CPL character-for-character. |
| `Qty` | Yes | Exact count of designators on that row. |
| `Manufacturer` | Yes | Verified Tier-1 vendor per `hardware/BOM.md` (`Espressif`, `Microchip`, `Texas Instruments`, `Silicon Labs`, `Analog Devices`, `STMicroelectronics`, `Hirose`, `Mill-Max`, `GCT`, `JST`, `TDK`, `Abracon`, `onsemi`, `Opsco`, `Raspberry Pi`, `GigaDevice`, `Kailh`, `Yageo`, `Murata`). |
| `MPN` | Yes | Exact orderable T&R MPN (e.g., `ESP32-S3-WROOM-1-N16R8`, `USB2514B-AEZC`, `CP2102N-A02-GQFN24R`, `MAX98357AETE+T`, `TPS2553DBVR`, `LM27762DSSR`, `FH35C-45S-0.3SHW(50)`, `SM02B-GHS-TB`, `USB4105-GF-A`, `SPM4020T-3R3M-LR`, `829-22-005-20-001101`, `399-10-105-10-008000`, `GD25Q16ESIGR`). |
| `Description` | Yes | Passives must state **Value + Tolerance + Voltage + Dielectric** (e.g., `22uF 20% 10V X5R 0805`, `100nF 10% 25V X7R 0603`). |
| `Package` | Yes | Standard footprint (`0603`, `0805`, `QFN-36`, `QFN-24`, `QFN-56`, `TQFN-16`, `12-WSON`, `SOP-8-208mil`, `SOT-23-6`, `SOT-23-5`, `SOT-23-3`, `SOT-583`, `UQFN-10`, `SMD-3225`). |
| `Type` | Yes | `SMT`, `THT` (`Mill-Max 829` & `399`), or `Hybrid` (`GCT USB4105-GF-A` paste-in-hole). |
| `Supplier` | Recommended | `DigiKey`, `Mouser`, or `LCSC`. |
| `Supplier PN` | Recommended | Exact distributor SKU verified in stock per `hardware/datasheets/README.md`. |
| `Remarks` | Recommended | Flag unpopulated parts **`DNP`** (`Recovery Pads` `GND`/`EN`/`GPIO0`, Pad `BOOTSEL`/`SWD` pads). State approved alternates (`Alt: USB2514BI-AEZG`, `Alt: TLV75533PDBVR`, `Alt: W25Q128JVSIQ`, `Alt: Bourns SRP4020TA-3R3M`) and **"No unauthorized suffix substitutions (e.g., NO USB2514B-AEZG, NO TPS2553-1DBVR, NO MAX98357AETE+ tray, NO GD25Q16ETIGR, NO 399-009000)"**. |

## 4. Pick-and-Place / Centroid (CPL) Schema

Export via `kicad-cli pcb export pos --format csv --units mm --use-drill-file-origin --smd-only --side both <board>.kicad_pcb` (normalized to the column headers below) into one `owo-mobo-<rev>-CPL.csv` (or `owo-pad-<rev>-CPL.csv`) with explicit `Layer` values (`Top` / `Bottom`). Omit THT-only (`Mill-Max 829`/`399`) and `DNP` rows.

| Column Header | Format |
|---|---|
| `Designator` | Exact match to BOM SMT/Hybrid designators and silkscreen (`U1`, `R12`, `D1`). |
| `Mid X` | Geometric component center X in **mm** relative to board origin `(0,0)`. |
| `Mid Y` | Geometric component center Y in **mm** relative to board origin `(0,0)`. |
| `Layer` | `Top` or `Bottom`. |
| `Rotation` | Degrees `0`–`360` CCW relative to footprint zero-orientation. |

## 5. Assembly / Polarity Drawing Checklist (`Assembly-Top.pdf`, `Assembly-Bottom.pdf`)

Export vector PDFs showing board outline, part courtyards, legible reference designators, and explicit polarity/Pin-1 markers for every polarized device:

- **IC Pin-1 dots/chamfers (Terminal):** `USB2514B-AEZC` (QFN-36), `CP2102N-A02-GQFN24R` (QFN-24), `MAX98357AETE+T` (TQFN-16), `LM27762DSSR` (12-WSON), `TPS562201DDCR`, `TPS2553DBVR` (×3), `USBLC6-2SC6` (×3), `TPS7A2033PDBVR`, `SN74LV1T34DBVR`.
- **IC Pin-1 dots/chamfers (OwO Pad):** `RP2040` (QFN-56), `GD25Q16ESIGR` (208-mil SOP-8), `TPS2116DRLR` (SOT-583), `TS3USB221ARSER` (UQFN-10), `TPS7A2033PDBVR`, `USBLC6-2SC6` (×2), `SN74LV1T34DBVR`.
- **FPC & Audio connectors:** Explicit Pin 1 vs Pin 45 marker on `FH35C-45S-0.3SHW(50)`; explicit Pin 1 (`+` / `-`) orientation on right-angle **`JST SM02B-GHS-TB`** (`4.25 mm` mated H facing rear speaker harness).
- **Audio power decoupling:** Highlight the **`2× 22 µF 10 V 0805` X5R MLCCs** downstream of the 3rd `TPS2553DBVR` (non-polarized ceramic — zero tall electrolytic cans!).
- **Addressable LEDs:** Cathode/Pin-1 chamfer on all `6×` Terminal `SK6812MINI-E` and all **`7×` dual-side Pad `SK6812MINI-E`** (`3×` bottom-mounted shining `+Z` per-key + `4×` top-mounted shining `-Z` underglow) with explicit **"REVERSE-MOUNT / THROUGH-CUTOUT"** orientation callouts.
- **THT Pogo Headers:** Explicit Pin-1 (`5V` at `X = -5.08 mm`, through Pin 5 `POGO_DOCK_ID` at `X = +5.08 mm`) alignment note on 5-pin `Mill-Max 829-22-005-20-001101` (Terminal) and `Mill-Max 399-10-105-10-008000` (Pad) seated flush on `Z = 8.90 mm` PCB top face (`Z_pogo = 10.17 mm` contact centerline / `11.44 mm` insulator top).
- **DNP shading:** Cross-hatch and label `DNP` on bench-only `Recovery Pads` (`GND`, `EN`, `GPIO0`) and Pad `BOOTSEL`/`SWD` pads.

## 6. `FAB-NOTES.txt` Template

Place an identical copy inside `01-pcb-pcba/FAB-NOTES.txt` and inside `owo-mobo-<rev>-gerbers.zip`:

```text
OWO TERMINAL S1-AUDIO (V3) SINGLE MOTHERBOARD — FABRICATION & ASSEMBLY NOTES
Revision: <rev> (Locked ADR-0011 / ADR-0012)

1. BOARD STACKUP & DIMENSIONS
   - Dimensions: 70.0 x 48.0 mm (OwO Pad: 72.0 x 34.5 mm)
   - Layers: 4-Layer FR-4 (TG150+)
   - Finished Thickness: 1.6 mm (+/-10%)
   - Stackup: L1 (Top Signal/USB) / L2 (Solid GND) / L3 (Power/Signal) / L4 (Bottom Signal/GND)
   - Copper Weight: 1 oz outer layers, 0.5 oz (or 1 oz) inner layers
   - RF Keepout: Maintain 9.5 x 23.0 mm 4-layer zero-copper keepout at -X ESP32-S3 antenna edge.

2. CONTROLLED IMPEDANCE
   - 90 Ohm (+/-10%) differential impedance on L1 USB 2.0 D+/D- pairs referenced to L2 GND.
   - PCBWay CAM is authorized to adjust USB diff trace width/gap slightly per production prepreg stackup to hit 90 Ohm +/-10%.

3. SURFACE FINISH, MASK & SILKSCREEN
   - Surface Finish: ENIG (2U" Gold), Lead-Free RoHS — DO NOT SUBSTITUTE HASL (0.3 mm pitch FPC & WSON/QFN coplanarity required).
   - Solder Mask: Matte Black (top & bottom).
   - Silkscreen: White (top & bottom).
   - Order Number: Remove PCBWay order number (or place on Bottom silkscreen outside -X ESP32-S3 antenna keepout).

4. SMT ASSEMBLY, THT & STENCIL
   - Stencil: 0.10 mm (4 mil) electropolished laser-cut stainless stencil for 0.3 mm pitch Hirose FH35C-45S-0.3SHW(50), 12-WSON, and TQFN-16/QFN parts.
   - Polarity: Follow Assembly-Top.pdf / Assembly-Bottom.pdf for Pin-1 markers, JST SM02B-GHS-TB orientation, and reverse-mount SK6812MINI-E cutouts.
   - THT Connectors: Seat 5-pin Mill-Max 829-22-005-20-001101 (Terminal) / 399-10-105-10-008000 (Pad) dead-flush to PCB top face (Z_pogo = 10.17 mm contact centerline / 11.44 mm insulator top).
   - DNP: Do not populate parts marked DNP in BOM (internal GND/EN/GPIO0 Recovery Pads).
   - Sourcing: Tier-1 silicon MPNs — NO substitutions without written engineering approval (lock MAX98357AETE+T, USB2514B-AEZC/BI-AEZG, TPS2553DBVR, GD25Q16ESIGR 208-mil, 829-22-005-20-001101, 399-10-105-10-008000).

5. QUALITY & TESTING
   - Fabrication: IPC-A-600 Class 2, 100% electrical flying-probe test.
   - Assembly: IPC-A-610 Class 2, lead-free RoHS reflow.
```
