# OwO Terminal S1-Audio (V3) — 4-Layer PCB Layout & Routing Verification Report (`#7`)

> **GATE 1 `#22` HOLD (PRELIMINARY DATASHEET-LOCKED BUILD):** This layout is locked to canonical schematic `OwO-Terminal-S1-Audio-V3.sch` (`#23`), `OwO-Custom-Parts.lbr` (`#27`), `ADR-0011`, `ADR-0012`, and Black & Gold finish lock (`#41`). **Confirm physical `Hirose FH35C-45S-0.3SHW(50)` Pin-1 orientation against the bare AMOLED FPC and record physical Mill-Max/speaker/magnet calipers in `#22` BEFORE placing any PCBWay PCBA order!**

- **Canonical Routed Board:** [`OwO-Terminal-S1-Audio-V3.brd`](./OwO-Terminal-S1-Audio-V3.brd)
- **Board SHA-256:** `2c07740b969b30930c26ba175de467c8395ceac905d81cf1c152ffd8054f3830`
- **PCBWay Bundle:** [`pcbway/01-pcb-pcba/`](./pcbway/01-pcb-pcba/)
- **Board Envelope & Stackup:** `70.0 × 48.0 × 1.60 mm` (`R1.40 mm` corners, `Z = 7.30–8.90 mm`), 4-layer FR-4 TG150+ PCBWay `1×7628` (`1 oz` outer / `0.5 oz` inner)
- **Locked Surface Finish:** **Black & Gold** — **Matte Black LPI solder mask** (`≥ 0.127 mm` dam) + **ENIG `2U"`** immersion gold + **White silkscreen** (zero HASL, zero green mask)

## 1. Electrical & Routing Verification Summary

| Metric | Measured Result | Target / Spec | Status |
|---|---:|---|:---:|
| **Board Elements / Netlist Parity** | `154` parts / `107` nets | `154` / `107` (`1:1` with `.sch`) | **PASS** |
| **Unrouted Nets / Airwires** | **`0`** | `0` (`100%` routed) | **PASS** |
| **L2 Inner GND Signal Wires** | **`0`** | `0` (solid unbroken `L2 GND` plane) | **PASS** |
| **`90°` Bends or Acute `< 90°` Acid Traps** | **`0`** | `0` (`45°` octilinear routing only) | **PASS** |
| **Copper Clearance / Courtyard Violations** | **`0`** | `0` (`≥ 0.10 mm` PCBWay DRU floor) | **PASS** |
| **`-X` `9.5 × 23.0 mm` L1–L4 RF Keepout** | `0` wires / `0` vias / explicit `L2` & `L3` cutouts | 100% copper-free + `X=9.90 mm` GND fence (`11` vias) | **PASS** |
| **Total Routed Segments / Vias** | `3468` wires / `530` vias (`0.30/0.55 mm`) | Zero micro-vias (`≥ 0.30 mm` drill, `0.125 mm` annular ring) | **PASS** |
| **SMT CPL / BOM Parity** | `139` SMT+Hybrid parts | `1:1` BOM↔CPL (excl. THT `J3`, `H1–H4`, `FID1–FID7`, DNP `TP1–TP3`) | **PASS** |

## 2. Locked Mechanical Coordinates (`ADR-0011` / `ADR-0012`)

| RefDes | Component | PCB `(X, Y)` mm | Rotation | Mechanical Lock Check |
|---|---|---:|:---:|---|
| `J1` | Host Upstream USB-C (`GCT USB4105-GF-A`) | `(21.00, 45.40)` | `R180` | `X_w = -14.00 mm`, `PCB_EDGE` flush `Y = 48.00 mm`, `Z = 10.50 mm` |
| `J2` | Hub Port 1 USB-C (`GCT USB4105-GF-A`) | `(49.00, 45.40)` | `R180` | `X_w = +14.00 mm`, `PCB_EDGE` flush `Y = 48.00 mm`, `Z = 10.50 mm` |
| `J3` | Front 5-Pin Pogo (`Mill-Max 829-22-005`) | `(35.00, 5.05)` | `R0` | `X_w = 0.00 mm`, `Z_pogo = 10.17 mm` CL, `2× Ø1.50` NPTH `0.54 mm` from `Y=0` |
| `U1` | `ESP32-S3-WROOM-1-N16R8` | `(16.25, 22.00)` | `R90` | Antenna `-X` into `[0.00..9.50, 10.50..33.50]` keepout |
| `J4` | Display ZIF (`Hirose FH35C-45S-0.3SHW(50)`) | `(43.50, 17.50)` | `R0` | `≥ 4.2 mm` front/rear actuator & FPC clearance; **GATE 1 `#22` HOLD** |
| `J5` | Speaker Header (`JST SM02B-GHS-TB`) | `(64.20, 36.20)` | `R180` | Facing rear speaker harness, `4.25 mm` mated H (`Z = 13.15 mm`) |
| `L1` | Buck Inductor (`TDK SPM4020T-3R3M-LR`) | `(60.60, 20.50)` | `R0` | `26.1 mm` from front N52 magnets (`≥ 15.0 mm` PASS) |
| `H1..H4` | M2.5 Mounting Holes (`Ø2.70 mm` NPTH) | `(4.5/65.5, 4.0/44.0)` | `R0` | Exact match to CNC brass base standoffs (`±30.5, 10/50 mm` World) |
| `D1..D6` | `6× SK6812MINI-E` Underglow | Perimeter (`≥ 6.5 mm` from RF) | `R0/R180/R270` | Uncrossed sequential daisy-chain; `3.60 × 3.20 mm` L46 cutouts |
| `FID1..FID7` | `1.0 mm` ENIG Optical Fiducials | 3 Global L-pattern + 2 `J4` + 2 `U2` | `R0` | Asymmetric global + fine-pitch local alignment |
| `TP1..TP3` | DNP Bench Recovery (`GND`, `EN`, `GPIO0`) | `(48.0/51.5/55.0, 8.50)` | `MR0` (Bottom) | Bare ENIG L4 test pads, zero external buttons |

## 3. High-Speed Differential & Critical Interface Audit

| USB 2.0 `90 Ω` Pair (`0.24 mm` L1) | `D+` Length | `D−` Length | Skew | Status |
|---|---:|---:|---:|:---:|
| `USB_UPSTREAM_HOST_CONNECTOR_D_POSITIVE` / `USB_UPSTREAM_HOST_CONNECTOR_D_NEGATIVE` | `8.16 mm` | `8.16 mm` | `0.00 mm` | `<= 0.50 mm` PASS |
| `USB_DOWNSTREAM_PORT1_CONNECTOR_D_POSITIVE` / `USB_DOWNSTREAM_PORT1_CONNECTOR_D_NEGATIVE` | `8.16 mm` | `8.16 mm` | `0.00 mm` | `<= 0.50 mm` PASS |
| `USB_PORT3_CP2102N_BRIDGE_D_POSITIVE` / `USB_PORT3_CP2102N_BRIDGE_D_NEGATIVE` | `6.01 mm` | `6.01 mm` | `0.00 mm` | `<= 0.50 mm` PASS |
| `USB_PORT2_ESP32_NATIVE_D_POSITIVE` / `USB_PORT2_ESP32_NATIVE_D_NEGATIVE` | `30.11 mm` | `30.11 mm` | `0.00 mm` | `<= 0.50 mm` PASS |
| `USB_UPSTREAM_HUB_D_POSITIVE` / `USB_UPSTREAM_HUB_D_NEGATIVE` | `22.54 mm` | `22.54 mm` | `0.00 mm` | `<= 0.50 mm` PASS |
| `USB_DOWNSTREAM_PORT1_HUB_D_POSITIVE` / `USB_DOWNSTREAM_PORT1_HUB_D_NEGATIVE` | `32.55 mm` | `32.23 mm` | `0.32 mm` | `<= 0.50 mm` PASS |
| `POGO_DOCK_CONNECTOR_D_POSITIVE` / `POGO_DOCK_CONNECTOR_D_NEGATIVE` | `4.33 mm` | `4.31 mm` | `0.02 mm` | `<= 0.50 mm` PASS |
| `USB_PORT4_POGO_HUB_D_POSITIVE` / `USB_PORT4_POGO_HUB_D_NEGATIVE` | `25.45 mm` | `25.55 mm` | `0.10 mm` | `<= 0.50 mm` PASS |

- **`24.000 MHz` Crystal (`Y1` + `C8/C9` `27 pF C0G`):** `XTALIN = 7.47 mm`, `XTALOUT = 7.31 mm` (skew `0.17 mm`), surrounded by stitched `L1` `GND` guard ring, zero `L3`/`L4` traces beneath `Y1`.
- **`50 Ω` Display QSPI (`U1` → `33 Ω` `R33..R39` → `J4`):** `DISPLAY_QSPI_CLOCK` total `17.15 mm ≤ 35.0 mm`; all 7 `33 Ω` source-damping resistors within `≤ 5.5 mm` of `U1` pins.
- **Rear Class-D Audio (`U13` `MAX98357AETE+T` → `J5` `SM02B-GHS-TB`):** `AUDIO_SPEAKER_OUTPUT_POSITIVE` `7.06 mm` / `NEGATIVE` `5.60 mm` at `0.50 mm` trace width (`≥ 0.38 mm` copper-to-copper gap, `0` Net Class 4 violations), powered via 3rd `TPS2553DBVR` (`U14`) + `2× 22 µF 0805` (`C46/C47`).

## 4. Phase B Live Autodesk Fusion Handoff Status

- **Phase A (Local Layout, 4-Layer Routing, Gerbers/BOM/CPL/`FAB-NOTES.txt`, TDD):** **COMPLETE (`11/11` `test_terminal_pcb.py` + `14/14` `test_terminal_schematic.py` PASS, `xmllint` PASS, PCBWay validator `GREEN`)**.
- **Phase B (Live Autodesk Fusion Electronics Push, DRC, Export & Archive Refresh):** **COMPLETE (`OwO/OwO Terminal/OwO-Terminal-S1-Audio-V3`)**:
  - `fusion-electronics:routing_status`: **`0` unrouted connections, `0` unrouted nets** (`3401` segments, `530` vias, `2797.8 mm` routed length).
  - `fusion-electronics:run_drc`: **`0` real board DRC errors** (`0` Copper Clearance, `0` Drill Clearance, `0` Component Exclude Clearance, `0` Air Wires). Only `8` datasheet-internal `GCT USB4105-GF-A` milled shield-slot `Board Outline Clearance` notes on `J1` (`X = 18.0155, 18.2921, 23.7076, 23.9846 mm; Y = 41.3075–41.3084 mm`) and `J2` (`X = 46.0155, 46.2921, 51.7076, 51.9846 mm; Y = 41.3075–41.3084 mm`).
  - Native archives refreshed from Fusion (`OwO-Terminal-S1-Audio-V3.fprj`, `.fsch`, `.fbrd`), landscape routed board PDF exported (`OwO-Terminal-S1-Audio-V3-pcb.pdf`), and SHA-256 recorded in `fusion-signoff.json`.
