# OwO Pad `2×1` Rev A — ECAD Verification Report (`#29`)

- **Design Target:** `2×1` Smooth-Top **OwO Pad** (`72.00 × 34.50 × 1.60 mm`, `Z = 7.30–8.90 mm`, `ADR-0011` + `ADR-0012` + `PR #39`)
- **Fusion Cloud Location:** `OwO/OwO Pad/OwO-Pad-2x1`
- **Library Source:** 100% `OwO/Libraries/OwO-Custom-Parts.flbr` (`hardware/ecad/libraries/OwO-Custom-Parts.lbr`)
- **Board Finish (Black & Gold):** **Matte Black** LPI solder mask + **ENIG 2U"** immersion gold + **White** silkscreen (`1×7628` 4-layer `1.6 mm` FR-4 TG150+)
- **Companion Switch Plate:** `71.60 × 24.40 × 1.50 mm` 2-layer FR-4 (**Matte Black** + **ENIG 2U"**) under `switch-plate/`

## 1. Summary Metrics

- **Total Physical Board Elements:** `88` (includes `4×` M2.0 mounting holes, `5×` fiducials, `5×` DNP bench recovery pads)
- **Unique Consolidated Resistor SKUs:** `7` (`RESISTOR_0603_100K, RESISTOR_0603_10K, RESISTOR_0603_1K0, RESISTOR_0603_220R, RESISTOR_0603_27R4, RESISTOR_0603_330K, RESISTOR_0603_5K1`)
- **Unique Consolidated Capacitor SKUs:** `6` (`CAPACITOR_0603_100NF, CAPACITOR_0603_10UF, CAPACITOR_0603_15PF, CAPACITOR_0603_1UF, CAPACITOR_0603_2UF2, CAPACITOR_0805_22UF`)
- **Passive SKU Consolidation (`AGENTS.md` Rule 7):** `0` new feeder reels added beyond `hardware/ecad/libraries/passive-bom-consolidation.md`.
- **Firmware Pinout Lock (`firmware/owo-pad/core/owo_pad_pins.h` & `keyboard.json`):**
  - `GP2` (`Pin 4`) → `KEY_SWITCH_LEFT_GPIO2` (`SW1`, `X_w = -19.05 mm`)
  - `GP3` (`Pin 5`) → `KEY_SWITCH_MIDDLE_GPIO3` (`SW2`, `X_w = 0.00 mm`)
  - `GP4` (`Pin 6`) → `KEY_SWITCH_RIGHT_GPIO4` (`SW3`, `X_w = +19.05 mm`)
  - `GP16` (`Pin 27`) → `AMBIENT_RGB_DATA_3V3` → `SN74LV1T34DBVR` → `220 Ω` → `D1..D7` (`≤ 148.2 mA` FW cap)
  - `GP29` (`Pin 41`) → `USB_SOURCE_DETECT_MCU_GPIO29` ← `1.0 kΩ` ← `TPS2116 ST` (`10 kΩ` PU to `SYSTEM_3V3`)

## 2. Critical Hardware Lock Verification

| Lock / Rule | Verified Implementation |
|---|---|
| **`ADR-0012` 5-Pin Pogo Target** | `J2` `Mill-Max 399-10-105-10-008000` @ `(36.00, 30.80, R0)` (`X_w = 0.00 mm`, `Z_pogo = 10.17 mm` centerline); 1:1 World-X polarity (`1:5V, 2:D-, 3:D+, 4:GND, 5:POGO_DOCK_ID`); Pin 5 tied to `GND` via shared `R13 = 10.0 kΩ` |
| **`ADR-0011` Shifted Rear USB-C** | `J1` `GCT USB4105-GF-A` @ `(8.50, 31.90, R180)` (`X_w = -27.50 mm`, `≥ 2.05 mm` Al web to left magnet); independent `R1/R2 = 5.1 kΩ` CC1/CC2 pulldowns; `L3` non-GND pour pulled back from plated shield slots |
| **Zero Back-Feed Power/USB Mux** | Split `USBLC6-2SC6` (`U5` → `PAD_USBC_5V_VBUS`, `U6` → `PAD_POGO_5V_VBUS`); `TPS2116` `MODE = VIN1`, purely resistive `PR1 = 330 kΩ / 100 kΩ` (`4.30 V`, NO cap on `PR1`), `C5 = 22 µF 0805` holdup, `ST` pulled up to `SYSTEM_3V3`; `TS3USB221A` `1D± = Pogo`, `2D± = USB-C`, `OE# = GND` |
| **`PR #39` RP2040 Clock & Flash** | Official `Abracon ABM8-272-T3` (`12.000 MHz`, `CL = 10 pF`, `≤ 50 Ω` ESR) + `C23/C24 = 15 pF C0G` + `R9 = 1.0 kΩ` `XOUT` damping; `GigaDevice GD25Q16ESIGR` (`208-mil SOP-8` matching `W25Q128JVSIQ`) |
| **Dual-Side `7× SK6812MINI-E`** | `D1–D3` per-key (`MR0`, BOTTOM, shines `+Z` into `Cherry MX2A-G1NA`) + `D4–D7` coplanar underglow (`TOP`, shines `-Z` into `Z = 4.5–6.7 mm` Diffuser Rim) |
| **PCB Routing Rules 1–7** | Rule 1: `1–10 µF + 100 nF` at every active IC (`VIN1/VIN2 = 10.1 µF`); Rule 2/3: `0` 90° bends / `0` acute angles; Rule 4: unbroken `L2 GND` + `3×3` RP2040 EPAD vias + `0.24 mm` L1 USB diff pairs; Rule 5: verbose plain-English nets; Rule 6: 100% custom library; Rule 7: consolidated passive BOM |
| **PCBWay Black & Gold Spec** | Matte Black LPI solder mask + ENIG 2U" immersion gold + White silkscreen + gang-opened `tStop` on `0.40 mm` pitch `RP2040`/`TS3USB221A` + `0.10 mm` stencil + Kailh `Layer=Bottom` `(-0.635, +3.81 mm)` CPL centroid offset |

## 3. Live Autodesk Fusion Sign-Off

- **Cloud Design:** `OwO/OwO Pad/OwO-Pad-2x1` (Board `v3`)
- **Project / Schematic / Board URNs:** `urn:adsk.wipprod:dm.lineage:IkkYchfzTmSIIKb3Y46weg` / `urn:adsk.wipprod:dm.lineage:0glNN6cURsmlzoG7VPoKiQ` / `urn:adsk.wipprod:dm.lineage:08vRjYFERPGzdOGbZu29aQ`
- **Live `run_erc`:** `0` errors (`54` benign `code 104` verbose supply-pin warnings across `2` sheets, `216` parts)
- **Live `run_drc` (`pcbway-4layer-1.6mm-enig.dru`):** `0` board errors, `0` airwires (`1157` wires, `253` vias; `4` footprint-internal official GCT `J1` datasheet boss-hole notes)
- **3D PCB Push (`push_3d`):** `unsupported_in_installed_fusion_build`
