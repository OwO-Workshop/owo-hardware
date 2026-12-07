# OwO Terminal S1-Audio (V3) — 4-Layer PCB Layout & Routing Verification Report (`#7`)

> **GATE 1 `#22` HOLD (PRELIMINARY DATASHEET-LOCKED BUILD):** This layout is locked to canonical schematic `OwO-Terminal-S1-Audio-V3.sch` (`#23`), `OwO-Custom-Parts.lbr` (`#27`), `ADR-0011`, `ADR-0012`, and Black & Gold finish lock (`#41`). **Confirm physical `Hirose FH35C-45S-0.3SHW(50)` Pin-1 orientation against the bare AMOLED FPC and record physical Mill-Max/speaker/magnet calipers in `#22` BEFORE placing any PCBWay PCBA order!**

- **Canonical Routed Board:** [`OwO-Terminal-S1-Audio-V3.brd`](./OwO-Terminal-S1-Audio-V3.brd)
- **Board SHA-256:** `c9ce77165105d08834c438ee4b6cc59f78c9d9c827a9f1516dc70ac85af724f6`
- **PCBWay Bundle:** [`pcbway-kicad10/01-pcb-pcba/`](./pcbway-kicad10/01-pcb-pcba/)
- **Board Envelope & Stackup:** `70.0 × 48.0 × 1.60 mm` (`R1.40 mm` corners, `Z = 7.30–8.90 mm`), 4-layer FR-4 TG150+ PCBWay `1×7628` (`1 oz` outer / `0.5 oz` inner)
- **Locked Surface Finish:** **Black & Gold** — **Matte Black LPI solder mask** (`≥ 0.127 mm` dam) + **ENIG `2U"`** immersion gold + **White silkscreen** (zero HASL, zero green mask)

## 1. Electrical & Routing Verification Summary

| Metric | Measured Result | Target / Spec | Status |
|---|---:|---|:---:|
| **Board Elements / Netlist Parity** | `154` parts / `109` nets | `154` / `109` (`1:1` with `.kicad_sch`) | **PASS** |
| **Unrouted Nets / Airwires** | **`0`** | `0` (`100%` routed) | **PASS** |
| **L2 Inner GND Signal Wires** | **`0`** | `0` (solid unbroken `L2 GND` plane) | **PASS** |
| **`90°` Bends, Acute Traps or Mid-Segment X/T Crossings** | **`0`** | `0` (`45°` octilinear routing only) | **PASS** |
| **Copper Clearance, Courtyard & L46 Milling Violations** | **`0`** | `0` (`≥ 0.10 mm` Cu, `≥ 0.30 mm` edge/milling) | **PASS** |
| **`-X` `9.5 × 23.0 mm` L1–L4 RF Keepout** | `0` wires / `0` vias / explicit `L2` & `L3` cutouts | 100% copper-free + `X=9.90 mm` GND fence (`11` vias) | **PASS** |
| **Total Routed Segments / Vias** | `3613` wires / `584` vias (`0.30/0.55 mm`) | Zero micro-vias (`≥ 0.30 mm` drill, `0.125 mm` annular ring) | **PASS** |
| **SMT CPL / BOM Parity** | `139` SMT+Hybrid parts | `1:1` BOM↔CPL (excl. THT `J3`, `H1–H4`, `FID1–FID7`, DNP `TP1–TP3`) | **PASS** |

## 2. Locked Mechanical Coordinates (`ADR-0011` / `ADR-0012`)

| RefDes | Component | PCB `(X, Y)` mm | Rotation | Mechanical Lock Check |
|---|---|---:|:---:|---|
| `J1` | Host Upstream USB-C (`GCT USB4105-GF-A`) | `(21.00, 45.40)` | `R180` | `X_w = -14.00 mm`, `PCB_EDGE` flush `Y = 48.00 mm`, `Z = 10.50 mm` |
| `J2` | Hub Port 1 USB-C (`GCT USB4105-GF-A`) | `(49.00, 45.40)` | `R180` | `X_w = +14.00 mm`, `PCB_EDGE` flush `Y = 48.00 mm`, `Z = 10.50 mm` |
| `J3` | Front 5-Pin Pogo (`Mill-Max 829-22-005`) | `(35.00, 5.05)` | `R0` | `X_w = 0.00 mm`, `Z_pogo = 10.17 mm` CL, `2× Ø1.50` NPTH `0.54 mm` from `Y=0` |
| `U1` | `ESP32-S3-WROOM-1-N16R8` | `(16.25, 22.00)` | `R90` | Antenna `-X` into `[0.00..9.50, 10.50..33.50]` keepout |
| `J4` | Display ZIF (`Hirose FH35C-45S-0.3SHW(50)`) | `(45.40, 14.80)` | `R270` (`+X` mouth) | `k ↔ 46-k` mirrored pinout, `≥ 6.0 mm` clear `+X` FPC corridor (`15.02 mm` slack), `PANEL PIN 1 (PAD 45)` silkscreen; **GATE 1 `#22` HOLD** |
| `J5` | Speaker Header (`JST SM02B-GHS-TB`) | `(59.60, 35.80)` | `R180` | Shifted west of `H4` M2.5 standoff (`≥ 4.5 mm` plug/wire corridor), `Z = 13.15 mm` |
| `L1` | Buck Inductor (`TDK SPM4020T-3R3M-LR`) | `(60.60, 20.50)` | `R0` | `26.1 mm` from front N52 magnets (`≥ 15.0 mm` PASS) |
| `H1..H4` | M2.5 Mounting Holes (`Ø2.70 mm` NPTH) | `(4.5/65.5, 4.0/44.0)` | `R0` | Exact match to CNC brass base standoffs (`±30.5, 10/50 mm` World) |
| `D1..D6` | `6× SK6812MINI-E` Underglow | Perimeter (`≥ 6.5 mm` from RF) | `R0/R180/R270` | Uncrossed daisy-chain; `3.60 × 3.20 mm` L46 cutouts (`1.20 mm` FR-4 web on all 6) |
| `FID1..FID7` | `1.0 mm` ENIG Optical Fiducials | 3 Global L-pattern + 4 perimeter | `R0` | Asymmetric global + perimeter optical alignment (`Ø2.0 mm` `GTS` mask openings) |
| `TP1..TP3` | DNP Bench Recovery (`GND`, `EN`, `GPIO0`) | `(48.0/51.5/55.0, 8.50)` | `MR0` (Bottom) | Bare ENIG L4 test pads with individually centered bottom silkscreen labels |

## 3. High-Speed Differential, Critical Interface & Power Budget Audit

| USB 2.0 `90 Ω` Pair (`0.24 mm` outer layers) | `D+` Length | `D−` Length | Skew | Status |
|---|---:|---:|---:|:---:|
| `USB_UPSTREAM_HOST_CONNECTOR_D_POSITIVE` / `USB_UPSTREAM_HOST_CONNECTOR_D_NEGATIVE` | `8.16 mm` | `8.16 mm` | `0.00 mm` | `<= 0.55 mm` PASS |
| `USB_DOWNSTREAM_PORT1_CONNECTOR_D_POSITIVE` / `USB_DOWNSTREAM_PORT1_CONNECTOR_D_NEGATIVE` | `8.16 mm` | `8.16 mm` | `0.00 mm` | `<= 0.55 mm` PASS |
| `USB_PORT3_CP2102N_BRIDGE_D_POSITIVE` / `USB_PORT3_CP2102N_BRIDGE_D_NEGATIVE` | `6.01 mm` | `6.01 mm` | `0.00 mm` | `<= 0.55 mm` PASS |
| `USB_PORT2_ESP32_NATIVE_D_POSITIVE` / `USB_PORT2_ESP32_NATIVE_D_NEGATIVE` | `29.96 mm` | `29.96 mm` | `0.00 mm` | `<= 0.55 mm` PASS |
| `USB_UPSTREAM_HUB_D_POSITIVE` / `USB_UPSTREAM_HUB_D_NEGATIVE` | `20.60 mm` | `21.11 mm` | `0.51 mm` | `<= 0.55 mm` PASS |
| `USB_DOWNSTREAM_PORT1_HUB_D_POSITIVE` / `USB_DOWNSTREAM_PORT1_HUB_D_NEGATIVE` | `24.20 mm` | `24.20 mm` | `0.00 mm` | `<= 0.55 mm` PASS |
| `POGO_DOCK_CONNECTOR_D_POSITIVE` / `POGO_DOCK_CONNECTOR_D_NEGATIVE` | `4.33 mm` | `4.31 mm` | `0.02 mm` | `<= 0.55 mm` PASS |
| `USB_PORT4_POGO_HUB_D_POSITIVE` / `USB_PORT4_POGO_HUB_D_NEGATIVE` | `25.65 mm` | `25.65 mm` | `0.00 mm` | `<= 0.55 mm` PASS |

- **`24.000 MHz` Crystal (`Y1` + `C8/C9` `27 pF C0G`):** `XTALIN = 6.37 mm`, `XTALOUT = 6.58 mm` (skew `0.21 mm ≤ 1.00 mm`), zero `L3`/`L4` traces beneath `Y1`.
- **`50 Ω` Display QSPI & VDDIO Sequencing (`#199`, `U1` → `33 Ω` `R33..R39` → `J4`):** All 6 QSPI nets (`CLOCK`, `CHIP_SELECT_N`, `DATA0..3` + `_FPC`) routed **100% on `F.Cu`** over unbroken `In1.Cu` (`L2 GND`) with **zero `In2.Cu` crossings**, zero vias, and **`1.22 mm ≤ 2.00 mm` total length skew** across `CLK/D0–D3` (`33.80–35.02 mm`); `R33..R38` placed adjacent to `U1` (`3.56–5.06 mm < 6.0 mm` trace, strictly before midpoint) and `R39` immediately outside `U1.12` (`5.63 mm`, zero `In2.Cu` on `DISPLAY_RESET_*`). `VDDIO = 3.30 V ±1.5%` (`TPS7A2033PDBVR`) verified against `RM690B0 §7.1` abs max `+5.5 V` with boot/power-off sequencing and `R45/R46/R47` straps documented on Sheet 3.
- **Rear Class-D Audio (`U13` `MAX98357AETE+T` → `J5` `SM02B-GHS-TB`):** `AUDIO_SPEAKER_OUTPUT_POSITIVE` `7.69 mm` / `NEGATIVE` `6.59 mm` at `0.50 mm` trace width (Net Class `4` `AUDIO_SPK_DIFF`, `L1` only), powered via 3rd `TPS2553DBVR` (`U14`, `R49 = 33.0 kΩ`) + **`150 µF 10 V` EIA 3528-21 polymer tantalum (`C46`, `0%` DC-bias derating) + `22 µF 0805` MLCC (`C47`) + `100 nF` (`C48`)** (`#193`).
- **Buck Input & Port-1 Power Integrity (`#193`):** `C2` (`4.7 µF`) relocated directly adjacent to `U4` (`2.47 mm ≤ 2.50 mm` center-to-center on `0.50 mm` wide copper); Port-1 bulk cap `C21` upgraded to `150 µF 10 V` polymer tantalum (`≥ 120 µF` effective, USB 2.0 §7.2.4.1) with `R19 = 33.0 kΩ` (`I_OSmin = 716 mA ≥ 550 mA`); upstream `CC1`/`CC2` sensed by `ESP32-S3` `GPIO6`/`GPIO7` (`ADC1`) via `10 kΩ` series resistors `R57`/`R58` (`AUDIO_BCLK`/`LRCLK` reassigned to `GPIO47`/`GPIO48`).

### Single Host USB-C 5V Power Budget (`ADR-0011` / `ADR-0012` / `#193`)

| Subsystem / Rail | Switch / Regulator | Typical Current | Peak / Cap Current | Hot-Plug / Protection |
|---|---|---:|---:|---|
| Unswitched upstream `5V VBUS` | Direct (`J1`, `CC1`/`CC2` ADC1 sensed via `R57`/`R58`) | — | `9.00 µF` nom cap (`9.90 µF` max `+10%`) | `≤ 10.0 µF` USB 2.0 §7.2.4.1 PASS |
| `ESP32-S3` + `USB2514B` + `CP2102N` | `TPS562201DDCR` (`3.3 V` buck, `~90%` eff.) | `190 mA` @ 5V | `360 mA` @ 5V (Wi-Fi TX) | Local `C2` (`4.7 µF`, `2.47 mm` from `U4`) + `10 µF` / `0.1 µF` |
| `2.41"` `RM690B0` AMOLED | `LM27762DSSR` (`±3.6 V`) + `TPS7A2033` | `95 mA` @ 5V | `180 mA` @ 5V (full white) | Software-gated `DISPLAY_EL_BIPOLAR_ENABLE` |
| Rear Audio (`MAX98357A` `6 dB` = `1.61 W`) | 3rd `TPS2553DBVR` (`U14`, `R49 = 33.0 kΩ`) + `150 µF` polymer (`C46`) + `22 µF` (`C47`) | `120 mA` @ 5V | `380 mA` @ 5V (burst) | Soft-start isolated; `0 Ω` gain cap; `~157 µF` eff. @ 5V |
| Ambient Underglow (`6× SK6812MINI-E`) | `SN74LV1T34DBVR` level-shifted | `80 mA` @ 5V | `180 mA` @ 5V (FW cap) | Firmware brightness cap `≤ 200 mA` |
| Hub Port 1 Rear USB-C (Wooting UwU / peripheral) | `TPS2553DBVR` (`U5`, `R19 = 33.0 kΩ`, `716 mA` min) + `150 µF` polymer (`C21`) | `150 mA` @ 5V | `500 mA` @ 5V (USB 2.0 load) | Independent over-current `OCS_N`; `≥ 120 µF` eff. bulk |
| Hub Port 4 Front 5-Pin Pogo (`OwO Pad`) | `TPS2553DBVR` (`U6`, `500 mA` limit) | `90 mA` @ 5V | `250 mA` @ 5V (Pad cap) | Resistive `POGO_DOCK_ID` ADC gated |
| **Combined Typical / Typical Docked + UwU** | **Single USB-C 5V / 1.5 A–3.0 A host** | **`~725 mA`** | **`~1.35 A` typ peak / `1.85 A` worst-case** | Fits `5V / 1.5A` typ & `5V / 3.0A` USB-C host |

## 4. Verification & `ADR-0014` FOSS Toolchain Handoff (`#71` / `#72`)

- **Local Automated Verification (Post-Review Final Board `c9ce77165105`):**
  - `test_terminal_pcb.py` (`11/11` PASS): XML well-formedness, Black & Gold finish lock, `154`-element / `107`-net 1:1 parity, locked mechanical coordinates, `0` RF keepout violations, `0` courtyard/pad collisions, `0` L2 wires, `0` `90°`/acute bends or mid-segment X/T crossings, `0` unrouted nets, `0` copper/via/L46 milling clearance violations, `0` `Y1` L3/L4 keepout violations, high-speed USB/XTAL/QSPI/audio craft, BOM description & Gerber integrity checks.
  - `test_terminal_schematic.py` (`14/14` PASS), `xmllint --noout` PASS, and `validate_pcbway_package.py --pcb-only` **`GREEN`**.
- **Autodesk Fusion 360 Decommissioned (`ADR-0014`):**
  - Native **KiCad 10** (`OwO-Terminal-S1-Audio-V3.kicad_pro` / `.kicad_sch` / `.kicad_pcb` / [`kicad-signoff.json`](./kicad-signoff.json)) is the sole electrical master (`0` ERC, `0` DRC, `0` unconnected items, `OwO-Terminal-S1-Audio-V3-PCB.step` 3D export). All legacy Fusion/EAGLE binaries and cloud URNs were removed in `#31`.
