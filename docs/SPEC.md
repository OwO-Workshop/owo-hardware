# OwO Terminal & OwO Pad — Locked Hardware Technical Specification

Status: **v2.2 — Locked ADR-0011 V3 Rear-Audio `S1-Audio` + ADR-0012 5-Pin Resistive `POGO_DOCK_ID`** (per [`ADR-0011`](./adr/0011-v3-rear-audio-s1-and-p0-hardware-locks.md) & [`ADR-0012`](./adr/0012-5pin-resistive-pogo-dock-id.md) — `OwO Terminal S1-Audio (V3)` `78.0 × 67.0 × 50.0 mm` + `2×1` Smooth-Top `OwO Pad` `78.0 × 40.0 × 20.0 mm` + Coplanar `Z = 4.5–6.7 mm` RGB Light Bar + 5-Pin Resistive `POGO_DOCK_ID` Magnetic Pogo Dock)

## 1. Product Vision & Goals

**OwO** is an open-source visual & tactile-audio AI companion desktop hardware family comprising:
- **OwO Terminal S1-Audio (`V3`):** A sleek desktop AMOLED AI companion terminal (`78.0 × 67.0 × 50.0 mm`) with an integrated 4-port USB 2.0 hub, coplanar **Ambient RGB** underglow, and a drop-in factory-sealed rear-firing `300 Hz` micro-speaker behind a minimalist rear CNC micro-dot grille — preserving `ADR-0002`'s pure sculptural shell with **zero external buttons, zero rotary dial, zero tally LEDs, and zero touchscreen**.
- **OwO Pad (`2×1`):** A matching CNC matte-black detachable smooth-top 3-key hot-swap mechanical companion keypad (`78.0 × 40.0 × 20.0 mm`, `28.6–29.0 mm` to XDA PBT keycaps) that snaps magnetically onto the front of **OwO Terminal** with zero cables—or detaches anywhere on the desk over its own rear USB-C port (`X = -29.0 mm`).

Together they form a compact **`78.0 × 107.0 × 50.0 mm`** desktop cyberdeck with one continuous laser-level RGB light bar (`Z = 4.5–6.7 mm`, `0.00 mm` nominal step / `±0.079–0.097 mm` RSS), while **OwO Terminal**'s rear Hub Port 1 USB-C remains **100% backwards-compatible** with a **Wooting UwU Stealth** or any standard USB-C peripheral.

Primary goals:
1. **Gift-grade industrial design:** Matching CNC bead-blasted matte-black Type II anodized 6061-T6 aluminum housings (`6×` machined flank ribs, continuous unbroken `35.0°` AMOLED ramp, sleek rear micro-dot speaker grille), satin-brass **Weighted Bases** (`3.5 mm` exterior skirt), coplanar smoky polycarbonate **Diffuser Rims** (`Z = 4.5–6.7 mm`), **Black & Gold** PCBs (**Matte Black LPI solder mask + ENIG `2U"` immersion gold + White silkscreen**, with optional DRC-safe exposed-ENIG gold branding accents across Terminal PCB, Pad PCB, and Pad `1.5 mm` FR-4 switch plate), a flush `2.41"` 4:3 AMOLED, warm `300 Hz` rear-firing Foley audio, and 5-pin MX hot-swap sockets + `1.5 mm` Matte Black + ENIG `2U"` FR-4 switch plate with RGB clear-housing **`Cherry MX2A-G1NB`** baseline switches (100% compatible with `TTC Silent Bluish White V2` or any 3/5-pin MX switch, plus matte-black XDA PBT caps).
2. **Productizable open-source engineering:** Clean modular architecture, Tier-1 multi-year component longevity verified via official PDFs and live distributor stock (`hardware/datasheets/`), zero DIY acoustic chamber or O-ring leaks, `~7–9 min/unit` zero-solder assembly, **`$113.43`** small-batch (**`$86.50`** qty-100) Terminal BOM (`$157.79` / `$117.22` complete pair), and local **`owo ui hardware`** configuration (plus a zero-install GitHub Pages static web fallback).
3. **Zero-friction AI integration:** Open **Wire Protocol** plus the One Master CLI/UI/MCP layer (`owo hardware <action>`, `owo ui hardware`, `owo mcp --service hardware`) so any coding agent or local script drives **Avatar States**, **Status Cards**, **Foley Clips**, and **Ambient RGB** directly.
4. **Zero-maintenance ownership:** Single host USB-C cable (no wall power brick), zero external controls on **OwO Terminal**, no on-device web server, and unbrickable USB recovery/**Factory Wipe**.

---

## 2. System Architecture

```mermaid
flowchart LR
    HOST["Host PC / Mac (USB-C Power + Data)"] --> HUB["Microchip USB2514B-AEZC-TR (4-Port USB 2.0 Hub)"]

    HUB -->|"Port 1 + TPS2553DBVR + USBLC6-2SC6"| REAR_USB["Rear USB-C (GCT USB4105) -> Wooting UwU Stealth / Peripheral"]
    HUB -->|"Port 2 (Native USB)"| MCU["ESP32-S3-WROOM-1-N16R8 (CDC / WebSerial / JTAG)"]
    HUB -->|"Port 3"| UART["Silicon Labs CP2102N-A02-GQFN24R (UART0 + DTR/RTS Auto-Reset)"]
    HUB -->|"Port 4 + TPS2553DBVR + USBLC6-2SC6"| POGO["Front 5-Pin Magnetic Pogo Dock (Z=10.17 mm, Mill-Max 829-22-005)"]
    MCU <-->|"POGO_DOCK_ID ADC (1.35-1.95V) / POGO_DOCK_POWER_ENABLE"| POGO
    UART --> MCU
    POGO -->|"Zero-Cable Snap-On (10k ID->GND)"| PAD["OwO Pad (RP2040 + W25Q16JVSSIQ + 3-Key MX Hot-Swap + Rear USB-C)"]

    HOST -->|"5V VBUS (<=10uF unswitched)"| BUCK["TI TPS562201DDCR + TDK SPM4020T-3R3M-LR (3.3V Buck)"]
    BUCK --> MCU
    HOST -->|"5V VBUS"| DISP_PWR["Display Rails (LM27762DSSR + TPS7A2033PDBVR)"]
    HOST -->|"5V VBUS -> 3rd TPS2553DBVR Soft-Start -> 2x 22uF MLCC"| AMP["ADI MAX98357AETE+T (6 dB) -> JST SM02B-GHS-TB"]
    AMP -->|"4 Ohm, 1.61W"| SPK["Same Sky CES-693118-34L200 (300 Hz, Rear Micro-Dot Grille)"]
    HOST -->|"5V VBUS (<=200mA SW Cap)"| RGB["6x SK6812MINI-E RGB (Coplanar Z = 4.5-6.7 mm Rim)"]

    MCU -->|"QSPI"| AMOLED["2.41-inch 600x450 BOE B024JMV / AB-J240-A800R AMOLED (No Touch)"]
    MCU -->|"I2S (300 Hz HPF)"| AMP
    MCU -->|"RMT GPIO"| LVL["TI SN74LV1T34DBVR (3.3V->5V)"]
    LVL --> RGB
```

---

## 3. OwO Terminal Electrical & Single Motherboard Specification

### 3.1 Modular Sub-Block Philosophy

All core **OwO Terminal S1-Audio (`V3`)** electronics live on a single **`70.0 × 48.0 × 1.6 mm`** **Single Motherboard** (4-layer FR-4 `TG150+`, **Black & Gold finish**: **Matte Black LPI solder mask + ENIG `2U"` immersion gold + White silkscreen**, optional DRC-safe exposed-ENIG gold branding accents, mounted at **`Z = 7.30–8.90 mm`**) inside the open single-cavity `V3` housing (zero internal isolation bulkhead, zero O-rings).

The schematic and PCB layout are partitioned into cleanly decoupled functional sub-blocks with explicit signal/power boundaries:

| Sub-Block | Core Components (Verified Tier-1 MPNs) | Clean Interface Boundary |
|---|---|---|
| **USB Hub & IO** | `Microchip USB2514B-AEZC-TR` (Tape & Reel; alt `USB2514BI-AEZG-TR` / `USB2514BT/M2`) + `Abracon ABM8-24.000MHZ-B2-T` (`27 pF C0G` load caps), `TI TPS2553DBVR` (×3 total: Port 1, Port 4, Audio soft-start), `ST USBLC6-2SC6` (×3: upstream, Port 1, Port 4), `Littelfuse SMF5.0A` `5 V` VBUS hot-plug TVS (`D7`), `Nexperia PESD5V0S1BA` Pin-5 ESD (`D8`), `GCT USB4105-GF-A` (×2 rear USB-C), `Silicon Labs CP2102N-A02-GQFN24R` + `2× onsemi MMBT3904LT1G` (auto-reset only), `TI TPS562201DDCR` + `TDK SPM4020T-3R3M-LR` (`3.3 µH`, `Isat 5.0 A / Itemp 3.5 A`), co-lowered 5-pin `Mill-Max 829-22-005-20-001101` (`12.70 mm` W, **`Z_pogo = 10.17 mm`** contact centerline / `11.44 mm` insulator top, `2× Ø1.45 mm` min NPTH alignment holes) + shared `10 kΩ / 100 nF` `POGO_DOCK_ID` divider & RC filter (`ADR-0012`) | 5V VBUS (`9.0 µF` nom unswitched + `SMF5.0A` TVS), regulated 3.3V rail, USB2 D+/D− to MCU, UART0 TX/RX + `EN`/`GPIO0`, Port 1 rear USB-C, Port 4 front 5-pin pogo (`1: 5V`, `2: GND`, `3: D-`, `4: D+`, `5: POGO_DOCK_ID` per `#192`), `POGO_DOCK_ID_ADC` & `POGO_DOCK_POWER_ENABLE` (`10 kΩ` PD), single-point chassis `GND` boss `H4` |
| **MCU** | `Espressif ESP32-S3-WROOM-1-N16R8` (16 MB Flash, 8 MB Octal PSRAM; **`GPIO35–37` strictly `NC`**; `-X` `9.5 × 23.0 mm` 4-layer antenna keepout), internal Recovery Pads | QSPI bus, I2S (`BCLK`/`LRCLK`/`DIN`/`SD_MODE`), RMT RGB GPIO, `POGO_DOCK_ID_ADC`, `POGO_DOCK_POWER_ENABLE`, USB D+/D−, UART0, reset/boot lines |
| **Display + Rails** | `RM690B0` 2.41" AMOLED FPC connector (`Hirose FH35C-45S-0.3SHW(50)`, `0.10 mm` stencil, ENIG `2U"`), `TI LM27762DSSR` (`±3.6 V`), `TI TPS7A2033PDBVR` (`3.3 V`), reset/TE GPIOs | QSPI (`CS`, `CLK`, `D0–D3`), `RST`, `TE`, `PWR_EN`, 3.3V/5V input |
| **Rear Audio (`V3`)** | `Analog Devices MAX98357AETE+T` (Tape & Reel, `3×3 mm` TQFN-16, `0 Ω` `R_GAIN` → `6 dB`), 3rd shared `TI TPS2553DBVR` soft-start switch (`R49 = 33.0 kΩ`) feeding `150 µF 10 V` EIA 3528-21 polymer tantalum (`KEMET T520B157M010ATE070`, `C46`) + `22 µF 10 V 0805` X5R MLCC (`C47`) + `100 nF 0603` (`C48`), right-angle `JST SM02B-GHS-TB` (`4.35 mm` mated H → `Z = 13.25 mm`) | I2S (`BCLK`=`GPIO47`, `LRCLK`=`GPIO48`, `DIN`=`GPIO15`), `AMP_EN`/`SD_MODE`, 5V VBUS, GND, 2-pin speaker output to `Same Sky CES-693118-34L200` |
| **Ambient RGB** | `TI SN74LV1T34DBVR` 3.3V→5V level shifter, `6× Opsco SK6812MINI-E` reverse-mount LEDs aligned to `Z = 4.5–6.7 mm` Diffuser Rim, `220 Ω` damping + `10 kΩ` PD | Single RMT GPIO (`RGB_DATA`), 5V VBUS, GND |

### 3.2 Tier-1 BOM Policy & Verified P0 Electrical Locks

- **Fewest unique parts:** Consolidate passives and silicon aggressively (`3× TPS2553DBVR`, `3× USBLC6-2SC6`, `2× MMBT3904LT1G`, `3× GCT USB4105-GF-A` across the family; zero Hall IC or extra passive SKUs for `POGO_DOCK_ID`).
- **Standard packages:** `0603` passives (`0805` for `2× 22 µF 10 V` X5R audio MLCCs); `SOIC`, `QFN`, `WSON`, `SOT-23` ICs (zero BGA).
- **Tier-1 longevity & verified stock:** Core silicon strictly from verified high-stock Tier-1 manufacturers (`Espressif`, `Microchip`, `TI`, `Silicon Labs`, `Analog Devices`, `Same Sky`, `ST`, `Hirose`, `Mill-Max`, `GCT`, `TDK`, `Cherry`) audited in [`hardware/datasheets/README.md`](../hardware/datasheets/README.md).
- **Locked P0 Silicon Straps & Rules:**
  - **`USB2514B-AEZC-TR`** (Tape & Reel; 2nd source: active industrial `USB2514BI-AEZG-TR` / `USB2514BT/M2`; **never** tray `-AEZC` or discontinued commercial `USB2514B-AEZG`) MUST strap **`CFG_SEL[1:0] = 00`** (avoids macOS `100 mA` bus-powered rejection!), **`NON_REM[1:0] = 00`**, and **`10 kΩ` pull-ups on all 4 `OCS_N`** pins.
  - **`CP2102N-A02-GQFN24R`** (`4×4 mm` QFN-24 T&R) MUST include the mandatory **`VBUS` resistor divider (`49.9 kΩ / 100 kΩ`, `R30/R31` → `3.34 V` nom)** and tie **`VREGIN = VDD = 3V3_SYS`**.
  - **`ESP32-S3-WROOM-1-N16R8`** (`12-yr` longevity): **`GPIO35–37` strictly `NC`** (Octal PSRAM reserved); `-X` **`9.5 × 23.0 mm` 4-layer PCB antenna keepout** aligned to the `-X` brass RF relief pocket and smoky PC Diffuser Rim.
  - **5-Pin Resistive `POGO_DOCK_ID` Safety (`ADR-0012`):** OwO Pad ties Pin 5 (`POGO_DOCK_ID`) to `GND` via a shared `10 kΩ 0603` resistor; Terminal pulls Pin 5 up to `+3V3_SYSTEM` via a shared `10 kΩ 0603` resistor into an `ESP32-S3` ADC GPIO (`10 kΩ` series protection + `100 nF` RC filter). Firmware enables Port 4 `TPS2553DBVR` via `POGO_DOCK_POWER_ENABLE` (`10 kΩ` hardware pull-down ensuring `0.00 V` during boot/reset) **only** when `POGO_DOCK_ID_ADC` sits cleanly inside **`1.35–1.95 V`** (`~1.65 V` nominal), holding `0.00 V` when undocked (`> 2.8 V`) and rejecting dead shorts / paperclips / Wooting bezels (`< 0.5 V`). Eliminates `DRV5032FADBZR`, the Pad `Ø4×2 mm` trigger magnet, and the 3rd `MMBT3904LT1G` inverter.

### 3.3 Power & USB Topology

- **Host-powered only:** **OwO Terminal** draws power exclusively from a host PC/Mac USB-C port (`GCT USB4105-GF-A` at `X = -14.0 mm, Z = 10.5 mm`). Never designed for a wall adapter.
- **Upstream USB-C (`≤ 10 µF` Hot-Plug Compliant & `CC1`/`CC2` Host Current-Budget Sensing — `#193`):** Independent `5.1 kΩ` pulldowns on `CC1`/`CC2`, protected by `ST USBLC6-2SC6`. Total unswitched VBUS capacitance is held to **`9.00 µF` nominal (`9.90 µF ≤ 10.0 µF` at `+10%` MLCC tolerance, USB 2.0 §7.2.4.1)** by gating the Class-D audio rail behind the 3rd `TPS2553DBVR` soft-start switch and removing redundant `C35`/`C49`. Upstream `USB_UPSTREAM_HOST_CC1` / `CC2` are tapped through `10 kΩ` series protection resistors (`R57`/`R58`) into `ESP32-S3` `ADC1` (`GPIO6` = `ADC1_CH5`, `GPIO7` = `ADC1_CH6`; I2S `BCLK`/`LRCLK` reassigned to `GPIO47`/`GPIO48`) so firmware reads the host's advertised `Rp` voltage (`~0.41 V` = `500 mA` default USB / `~0.92 V` = `1.5 A` / `~1.68 V` = `3.0 A`) and dynamically caps RGB brightness, audio volume/gain, and Port-4 pogo power budget on `500 mA` USB-A hosts.
- **Hub Port 1 (Rear downstream USB-C — UwU Stealth / Peripheral Compatibility):** `GCT USB4105-GF-A` (`X = +14.0 mm, Z = 10.5 mm`) via `TI TPS2553DBVR` (`R19 = 33.0 kΩ` → `I_OSmin = 716 mA ≥ 550 mA` per `#193`, `56 kΩ` `CC1`/`CC2` to switched `VBUS_P1`) + `150 µF 10 V` EIA 3528-21 polymer tantalum (`C21`, `KEMET T520B157M010ATE070`, `≥ 120 µF` effective USB 2.0 §7.2.4.1) + `ST USBLC6-2SC6`. Keeps 100% backwards-compatibility with a **Wooting UwU Stealth** or any USB-C peripheral.
- **Hub Port 2 (ESP32-S3 Native USB):** Direct USB 2.0 connection for low-latency CDC/WebSerial **Wire Protocol** traffic and USB-JTAG debugging.
- **Hub Port 3 (Unbrickable Auto-Reset):** `Silicon Labs CP2102N-A02-GQFN24R` wired to `ESP32-S3` `UART0` plus dual `MMBT3904LT1G` `DTR`/`RTS` auto-reset into `EN` and `GPIO0`.
- **Hub Port 4 (Front 5-Pin Magnetic Pogo Dock — OwO Pad, `ADR-0012` / `#192`):** Drives the front co-lowered `Mill-Max 829-22-005-20-001101` (`1: 5V`, `2: GND`, `3: D-`, `4: D+`, `5: POGO_DOCK_ID`, `12.70 mm` width, **`Z_pogo = 10.17 mm`** contact centerline / `11.44 mm` insulator top, mandatory `2× Ø1.45 mm` min NPTH alignment holes), protected by shared `TI TPS2553DBVR` (gated by `ESP32-S3` `POGO_DOCK_POWER_ENABLE` w/ `10 kΩ` pull-down only when `POGO_DOCK_ID_ADC` is in `1.35–1.95 V`, keeping pins at `0.00 V` undocked, during reset, or on dead shorts) and `ST USBLC6-2SC6`.
- **System 3.3V rail:** `TI TPS562201DDCR` synchronous buck + **`TDK SPM4020T-3R3M-LR`** (`3.3 µH`, `Isat 5.0 A typ / Itemp 3.5 A typ`, `2.0 mm` max H; 2nd source `Bourns SRP4020TA-3R3M` `Isat 4.0 A / Irms 3.5 A`, `2.2 mm` max H).
- **Power budget target:** Combined worst-case load stays **`≤ 1.0–1.15 A`** (comfortable inside `1.5 A` USB-C; `~0.55–0.70 A` typical inside `900 mA` USB 3.0): ESP32-S3 + AMOLED `~250–350 mA`, **Ambient RGB** capped `≤150–200 mA`, `MAX98357A` Foley bursts `~90–180 mA` (`367 mA` sine peak), and one docked keypad (`OwO Pad` `≤180 mA` or `UwU Stealth` `~200–400 mA`).

### 3.4 Zero External Controls

- **No physical buttons, no rotary dial, no tally LEDs, no switches, and no touchscreen** on the exterior of **OwO Terminal** (`ADR-0002` pure sculptural shell preserved).
- Power state is binary: plugged in or unplugged.
- **Recovery Pads:** Three unpopulated internal test pads (`GND`, `EN`, `GPIO0`) on the **Single Motherboard** strictly for bench recovery.

### 3.5 Addressable RGB Sub-Circuit

- **Topology:** `6×` reverse-mount **`Opsco SK6812MINI-E`** LEDs powered from 5V VBUS with per-LED `100 nF` decoupling, aligned cleanly to the coplanar **`Z = 4.5–6.7 mm` Diffuser Rim** (`3.5 × 2.9 mm` Layer 46 PCB cutouts; footprint-identical 2nd source: `SK6812MINI-EA` / `WS2812B-Mini-E`).
- **Data path:** Driven by one `ESP32-S3` RMT GPIO through `TI SN74LV1T34DBVR` (`SOT-23-5`) 3.3V→5V level shifter (`220 Ω` series damping + `10 kΩ` input pulldown).
- **Software current cap:** Firmware enforces a hard global cap of **≤150–200 mA** across all **Ambient RGB** modes.

---

## 4. Display Specification

- **Panel class:** Standard 2.4" desktop terminal scale.
- **Locked panel & Tier-1 2nd source:** `2.41"` `600×450` (4:3 landscape) `RM690B0` QSPI AMOLED (`~311 PPI`, true-black emissive pixels): **`BOE B024JMV-N50-6DP0`** with Tier-1 Mouser-stocked 2nd-source **`American Bright LED AB-J240-A800R`** (`~20+` Mouser stock with datasheet; verify FPC pinout before final PO).
- **Connector & precision PCBA:** `Hirose FH35C-45S-0.3SHW(50)` 45-pin `0.3 mm` staggered ZIF (`0.10 mm` electropolished stencil, mandatory **ENIG `2U"`**; single-source Hirose, alternate reel `(99)`).
- **Flush CNC Pocket & Cover Glass (Path B):** Two-tier stepped CNC pocket on the `35.0°` ramp: **`54.16 × 41.32 × 0.83 ± 0.03 mm`** Tier-1 cover-glass ledge (`R0.80` corners) seating custom **`OWO-V3-GLS-001`** (`53.56 × 40.72 × 0.55 ± 0.03 mm` chemically strengthened aluminosilicate cover glass, `R0.75`, Side-B black silkscreen bezel mask w/ `49.16 × 36.92 mm` viewing aperture framing `48.96 × 36.72 mm` active area) on **`0.25 ± 0.025 mm` `3M VHB 4914` perimeter frame** (alt: `0.20 mm` black `3M VHB 5907`; **`-0.030 mm` nominal micro-recess, `±0.052 mm` RSS flushness**), over a **`51.96 × 39.12 × 2.15 ± 0.05 mm`** Tier-2 cradle with COTS **`1.00 mm` (`0.039"`) Rogers `PORON 4701-30`** backing (`43.0 × 37.0 mm`, stops at `X = +18.0 mm` clear of `+X` FPC exit; `33.0%` nom / `[21.2%, 44.8%]` RSS `< 50%` ASTM D3574 set limit, `12.5%` WC-min `> 0%` zero rattle, `53.5%` 4-term linear WC; `≥ 0.465 mm` WC rear gap dry-seated & `≥ 0.315 mm` WC even w/ optional `0.10–0.15 mm` OCA, satisfying `AB-J240-A800R` Note 7 `> 0.30 mm`; `≥ 0.365 mm` free clearance over `1.10 mm` folded FPC).
- **Touch interface:** Physically unconnected; **OwO Terminal** is strictly non-touch.
- **Early firmware prototyping:** Runs on an off-the-shelf **Waveshare 2.41" AMOLED dev board** before v1 **Single Motherboard** spins arrive.

---

## 5. Mechanical, Enclosure & Industrial Design

### 5.1 Locked Industrial Design Envelope — `OwO Terminal S1-Audio (V3)` (`ADR-0011`)

The final v1 mechanical envelope locks **`OwO Terminal S1-Audio (V3)` + `2×1` Smooth-Top `OwO Pad`** ([`docs/adr/0011-v3-rear-audio-s1-and-p0-hardware-locks.md`](./adr/0011-v3-rear-audio-s1-and-p0-hardware-locks.md)):

- **OwO Terminal `S1-Audio (V3)` dimensions:** **`78.0 mm` (W) × `67.0 mm` (D) × `50.0 mm` (H)**:
  - **Front vertical dock wall (`Y = 0.0 mm`):** **`20.0 mm`** (`Z = 0.0–20.0 mm`), matching `OwO Pad` & `Wooting UwU Stealth` at `0.00 mm` height step.
  - **Continuous unbroken `35.0°` display ramp:** `42.84 mm` horizontal run (`Y = 0.0–42.84 mm`), `30.00 mm` rise (`Z = 20.0–50.0 mm`), `52.30 mm` slope length.
  - **Flat smooth top crown:** **`24.16 mm`** deep (`Y = 42.84–67.0 mm`, `Z = 50.0 mm`).
  - **Signature CNC flank styling (`±X`):** **`6×` machined horizontal CNC flank ribs** on `±X` flanks; zero rotary dial, zero tally LEDs.
  - **Rear wall (`Y = +67.0 mm`):** **`2×` recessed `GCT USB4105-GF-A` USB-C ports at `X = ±14.0 mm, Z = 10.5 mm`** (`X = -14.0` Host Upstream, `X = +14.0` Hub Port 1 Downstream) + sleek **rear CNC micro-dot speaker grille** (`X ∈ [-24, +24]`, `Z ∈ [18.5, 38.5]`, `Ø1.5 mm` staggered hex pitch `2.2 mm`, local **`1.5 mm`** rear web thickness) centered cleanly above the USB-C ports.
- **Combined docked footprint (`Terminal V3 + Pad`):** **`78.0 × 107.0 × 50.0 mm`** with flush `0.00 mm` width, `20.0 mm` dock height, and coplanar `Z = 4.5–6.7 mm` RGB light-bar alignment.
- **Open single-cavity PCB packaging:** `70.0 × 48.0 mm` 4-layer **Matte Black LPI + ENIG `2U"` + White silkscreen** **Single Motherboard** at **`Z = 7.30–8.90 mm`** inside the single open CNC cavity (zero airtight bulkhead, zero shell O-rings, `~7–9 min/unit` zero-solder assembly).
- **LEGO scale homage reference:** Real `1:1` classic LEGO **`Part 3039`** (`2×2` `45°` short slope) + **`Part 3069`** (`2×1` smooth flat tile) / **`Part 2412b`**.

### 5.2 Materials, Finish, Brass Relief Pockets & Coplanar Plinth (PCBWay Turnkey)

- **Production main housings (`OwO Terminal V3` & `OwO Pad`):** CNC-machined `6061-T6` aluminum, fine bead-blasted (`#120`–`#150`), Type II matte-black anodized in the **same tank batch** with hairline `0.50 mm` chamfers.
- **Early structural prototypes:** MJF `HP PA12` black nylon (PCBWay) for rapid dimensional, **Magnetic Pogo Dock**, speaker fit, and **Hidden Coupling** verification.
- **Weighted Base (`3.5 mm` Exterior Skirt + Internal Ballast + Mandatory Relief Pockets):** CNC-machined `C36000` satin-brass (bead-blasted `#120` + matte clear lacquer) locked strictly to a **`3.5 mm` exterior skirt (`Z = 1.0–4.5 mm`) on BOTH units**. Extra Terminal brass ballast inside the internal base cavity includes two mandatory milled relief pockets:
  1. **Front `Mill-Max 829` Tail-Relief Pocket (`Z ≤ 4.20 mm`):** Clears `829` TH tails (`Z = 5.67 mm`, extending `4.50 mm` below `Z_pogo = 10.17 mm`) by **`+1.47 mm`**.
  2. **`-X` ESP32-S3 RF Relief Pocket (`14.4 × 28.0 mm`, `Z ≤ 3.50 mm`):** Gives **`+3.80 mm`** air gap beneath the `-X` `9.5 × 23.0 mm` PCB antenna keepout, aiming Wi-Fi/BLE radiation cleanly through the `Z = 4.5–6.7 mm` smoky PC **Diffuser Rim**.
- **Diffuser Rim (Mandatory Coplanar Light-Bar Datum — `ADR-0006` / `ADR-0011`):** Smoky-translucent polycarbonate rim locked strictly at **`Z = 4.5–6.7 mm` (`2.2 mm` high, `0.60 mm` inset)** on BOTH units (`76.8 × 65.8 mm` Terminal / `76.8 × 38.8 mm` Pad; **`0.00 mm` nominal / `±0.079–0.097 mm` RSS step**).
- **Desk interface:** COTS `1/16"` (`1.59 mm`) 50A matte-black silicone foot sheet with factory silicone-compatible PSA (knife/laser-cut for EVT, zero acrylic transfer tape) seated in a `0.59 ± 0.03 mm` underside brass pocket (`1.00 mm` nominal desk gap, `Z = 0.0–1.0 mm`), concealing bottom Torx fasteners.

### 5.3 Captive Zero-Pop-Out Magnetic Pogo Dock & Hidden Coupling

- **Co-Lowered Direct-Solder 5-Pin Pogo Match (`Z_pogo = 10.17 mm` contact centerline / `11.44 mm` insulator top, `0.00 mm` Z mismatch, `ADR-0012`):** Matching PCB height (`Z = 7.30–8.90 mm` on BOTH Terminal and Pad) mates Terminal's **`Mill-Max 829-22-005-20-001101`** (requires `2× Ø1.45 mm` min / `Ø1.50 mm` nom NPTH alignment holes at `X = ±5.08 mm`, `3.76 mm` forward of PTH row + `Ø0.84 mm` min PTH drills) directly onto Pad's **`Mill-Max 399-10-105-10-008000`** (`MM #1940` flat gold target face — NOT `-009000`!; `2.54 mm` pitch, `12.70 mm` width, `Ø0.66 mm` PTH drills; pin order `1: 5V`, `2: GND`, `3: D-`, `4: D+`, `5: POGO_DOCK_ID` per `#192`) at **`Z_pogo = 10.17 mm`** (`8.90 mm` PCB top + `1.27 mm` `.050"` plunger/target center; `11.44 mm` insulator top) with **zero riser mini-PCBs**.
- **Zero-Pop-Out Captive Magnet Architecture:** **`4×` metric `Ø8.0 × 3.0 mm` N52** magnets (`X = ±16.50 mm, Z = 14.80 mm`, Terminal `N`-Left / `S`-Right) installed from `-Z` into **captive blind CNC U-channels** behind **`0.50 ± 0.05 mm` solid 6061-T6 aluminum skin** + **`1.00 mm` Ni-plated `1018` cold-rolled steel bolted L-flange keeper** (`2× M2×4` screws from `-Z`) + **`3M Scotch-Weld DP420` Black** toughened epoxy. Delivers **`~1.39 kgf` net nominal** after `~2.94 N` 5-pin pogo push-back (`>1.0 kgf` worst-case) and is **physically impossible to pull out forward**.
- **5-Pin Resistive `POGO_DOCK_ID` Safety (`ADR-0012`):** Replaces the legacy Hall sensor (`DRV5032FADBZR`), `Ø4.0 × 2.0 mm` Pad trigger magnet, and 3rd `MMBT3904LT1G` inverter. OwO Pad ties Pin 5 (`POGO_DOCK_ID`) to `GND` via a shared `10 kΩ 0603` resistor; Terminal pulls Pin 5 up to `+3V3_SYSTEM` via `10 kΩ` → `10 kΩ / 100 nF` RC filter into an `ESP32-S3` ADC GPIO. Firmware enables `POGO_DOCK_POWER_ENABLE` (`10 kΩ` pull-down) into Port 4 `TPS2553DBVR` only inside **`1.35–1.95 V`** (`~1.65 V` nominal), holding `0.00 V` when undocked (`> 2.8 V`) and rejecting dead shorts / paperclips / magnetic Wooting bezels (`< 0.5 V`).
- **Rear Hub Port 1 USB-C (`UwU Stealth` & generic USB-C compatibility):** Rear downstream USB-C (`X = +14.0 mm, Z = 10.5 mm`) keeps 100% compatibility with a **Wooting UwU Stealth** or any third-party USB-C peripheral.

---

## 6. Rear-Firing Factory-Sealed Audio Subsystem (`V3` — `ADR-0011`)

Onboard audio is locked to a **drop-in factory-sealed pre-enclosed micro-speaker** with **zero DIY acoustic chamber, zero shell O-rings, zero polyfill, and zero tall electrolytic capacitors**:

- **Speaker Module:** **`Same Sky CES-693118-34L200`** (`69.6 × 31.0 × 17.9 mm`, `4 Ω`, `3 W/4 W`, **`F0 = 300 Hz`**, PU + Paper cone, `83 dB @ 1 W / 0.5 m`, Mouser `179-CES69311834L200` `718` in stock; PDF in `hardware/datasheets/same-sky-ces-693118-34l200.pdf`).
- **Mounting & Rear Micro-Dot Grille:** Sealed directly against the inner rear wall via the speaker's factory-installed **`T1.0 mm` single-sided adhesive EVA perimeter gasket** (`#136`, zero separate Poron gasket) aligned behind the rear CNC micro-dot grille (`X ∈ [-24, +24], Z ∈ [18.5, 38.5]`, `Ø1.5 mm` hex pitch `2.2 mm`, `1.5 mm` local rear web thickness) and positively preloaded by `2×` Top Shell ceiling retention ribs (`Y = 44.75..46.35 mm`, `+0.75 mm` rigid WC clearance) fitted with `2×` laminated **`2.00 mm` (`2× 1.00 mm`) Rogers `PORON 4701-30`** compliant preload pads (`+0.75 mm` nom / `+0.05 mm` WC-min / `+1.45 mm` WC-max preload incl. `±0.50` speaker + `±0.10` web + `±0.10` Poron = `25.0%` nom / `1.7%–48.3%` WC combined stack compression, eliminating the `+0.80 mm` nominal air gap). Verified **`0` BVH overlaps**: `+2.77 mm` normal to inner `35.0°` slope, `+2.00 mm` ceiling, `+1.70 mm`/side X, `+2.10 mm` above USB-C cutout, `+1.35 mm` above mated R/A JST header.
- **Amplifier, Power & Termination:** **`Analog Devices MAX98357AETE+T`** (`TQFN-16`, `0 Ω` `R_GAIN` → `6 dB` = **`1.61 W` `0%` clip → `85.1 dB @ 0.5 m`**) fed by a **3rd shared `TI TPS2553DBVR` soft-start switch** + **`2× 22 µF 10 V 0805` X5R MLCCs** (`+ 100 nF 0603`), terminating to right-angle **`JST SM02B-GHS-TB`** (`4.25 mm` mated H → `Z = 13.15 mm`) + `JST GHR-02V-S`.
- **Firmware DSP:** Mandatory **`300 Hz` 2nd-order HPF** protects the diaphragm and delivers warm, non-tinny **Foley Clips** and voice/notification cues.

---

## 7. OwO Pad Companion Keypad Specification

**OwO Pad** is the sibling `2×1` smooth-top 3-key mechanical companion keypad engineered to dock seamlessly with **OwO Terminal S1-Audio (`V3`)** or operate standalone anywhere on the desk.

### 7.1 Industrial Design, Locked `2×1` Smooth-Top Envelope & Materials (`ADR-0011`)

- **Locked `2×1` smooth-top envelope:** **`78.0 mm` (W) × `40.0 mm` (D) × `20.0 mm` (H)** (`28.6–29.0 mm` to top of `3×` matte-black XDA PBT keycaps on `19.05 mm` pitch; smooth flat anodized top deck; hairline `0.50 mm` 45° CNC chamfers) matching **OwO Terminal `V3`**'s `78.0 mm` width for a **`78.0 × 107.0 × 50.0 mm`** docked monolith.
- **Internal key-well & co-leveled PCB layout:** `3×` MX switches (`59.0 × 19.6 mm` CNC key well) centered forward at `Y_keys = -22.5 mm` inside a **`72.0 × 34.5 × 1.6 mm`** 4-layer **Matte Black LPI + ENIG `2U"` + White silkscreen** PCB co-leveled at **`Z = 7.30–8.90 mm`** (matching Terminal PCB Z-datum!) + **`1.5 mm` Matte Black LPI + ENIG `2U"` FR-4 switch plate**, leaving a clean rear bay housing the shifted standalone rear USB-C (`GCT USB4105-GF-A` at **`X = -29.0 mm, Z = 10.63 mm`** for `+1.06 mm` solid 6061 outer arch wall & `+2.86 mm` inner web next to the left `Ø8` magnet channel with pure 3-axis CNC `R0.80 mm` swept front X-dogbones), centered 5-pin `Mill-Max 399-10-105-10-008000` flat gold target strip (`X = 0.0 mm, 12.70 mm` W, **`Z_pogo = 10.17 mm`** contact centerline / `11.44 mm` insulator top, Pin 5 `POGO_DOCK_ID` → `10 kΩ` to `GND`), and captive `Ø8.0 × 3.0 mm` N52 magnets (`X = ±16.50 mm, Z = 14.80 mm`) + `1.00 mm` bolted `1018` steel keeper (zero `Ø4×2` trigger magnet pocket per `ADR-0012`).
- **Cohesive family aesthetic & Coplanar Plinth (`ADR-0006` / `ADR-0011`):** CNC bead-blasted matte-black Type II anodized `6061-T6` aluminum shell, `1.00 mm` recessed desk gap (`Z = 0.0–1.0 mm`, COTS `1/16"` `1.59 mm` 50A matte-black silicone w/ factory silicone PSA in `0.59 ± 0.03 mm` underside brass pocket), **`3.5 mm` exterior CNC `C36000` satin-brass Weighted Base skirt (`Z = 1.0–4.5 mm`, milled `Z = 3.70 mm` interior floor clearing `Kailh` sockets by `+1.75 mm` and `Mill-Max 399` tails by `+2.00 mm`)**, and **`2.2 mm` smoky polycarbonate Diffuser Rim (`Z = 4.5–6.7 mm`, `76.8 × 38.8 mm`, `0.60 mm` inset)** — laser-level coplanar with **OwO Terminal `V3`**.

### 7.2 Dual-Mode Connectivity (Snap-On + Standalone)

- **Snap-on docked mode (zero cables):** Rear-mounted flush **5-pin** flat gold **`Mill-Max 399-10-105-10-008000`** targets (`MM #1940`; `X = 0.0 mm, 12.70 mm` W, **`Z_pogo = 10.17 mm`** contact centerline / `11.44 mm` insulator top; `1: 5V`, `2: GND`, `3: D-`, `4: D+`, `5: POGO_DOCK_ID` tied to `GND` via shared `10 kΩ 0603` + `PESD5V0S1BA` ESD clamp per `ADR-0012` / `#192`) flanked by opposite-pole keyed captive `Ø8.0 × 3.0 mm` N52 magnets (`X = ±16.50 mm, Z = 14.80 mm`; Pad `S`-Left / `N`-Right) snap onto **OwO Terminal**'s front Hub Port 4 **Magnetic Pogo Dock**.
- **Standalone detached mode:** Dedicated rear `GCT USB4105-GF-A` USB-C receptacle (**`X = -29.0 mm, Z = 10.63 mm`**, `5.1 kΩ` CC pulldowns, `ST USBLC6-2SC6` ESD) lets **OwO Pad** run independently anywhere on the desk as a standalone 3-key USB HID keypad.
- **Safe source arbitration:** `TI TPS2116DRLR` priority power mux (USB-C priority, true RCB) + `TI TS3USB221ARSER` USB 2.0 1:2 switch + `2× ST USBLC6-2SC6` prevent back-feeding and stub reflections when switching modes.

### 7.3 Switches, Hot-Swap & Dual-Side RGB

- **Hot-swap sockets:** `3×` **5-pin MX hot-swap sockets (`Kailh CPG151101S11`)** accepting any 3-pin or 5-pin MX-compatible switch without soldering.
- **Tier-1 baseline & custom switch compatibility:** Locked Tier-1 RGB production baseline is **`Cherry MX2A-G1NB`** (`RGB: yes`, transparent top + translucent bottom with SMD LED opening for south-facing `SK6812MINI-E`, EAN `4025112106064`, DigiKey `1644-MX2A-G1NB-ND`, 5-pin PCB-mount tactile Brown seating cleanly into OwO Pad's **`1.5 mm` Matte Black LPI + ENIG `2U"` FR-4 switch plate** + 5-pin `Kailh CPG151101S11` sockets w/ `2× Ø1.70 mm` guide holes — actively stocked in single quantities); sockets remain **100% hot-swap compatible with `TTC Silent Bluish White V2`** (or any 3/5-pin silent tactile MX switch) for custom/personal builds, topped with matte-black 1U **XDA PBT** keycaps (`28.6–29.0 mm` assembled height).
- **Lighting (`7×` dual-side `SK6812MINI-E`):** `3×` bottom-mounted (`+Z` south-facing per-key) + `4×` top-mounted (`-Z` 4-corner coplanar `Z = 4.5–6.7 mm` Diffuser Rim underglow) driven via `TI SN74LV1T34DBVR`, software current-capped **`≤ 148.2 mA`**.

### 7.4 Firmware & Zero-Install Web Configurator

- **USB HID standard:** Runs native **QMK + Vial WebHID** on **`Raspberry Pi RP2040`** (`SC0914(7)`) clocked by Raspberry Pi's official **`Abracon ABM8-272-T3`** (`12.000 MHz`, `CL = 10 pF`, `50 Ω` max ESR, `15 pF C0G` load caps + `1 kΩ` XOUT damping resistor) + **`Winbond W25Q16JVSSIQ`** (16 Mbit / 2 MB, 208-mil SOP-8; 100% capacity- & footprint-matched 2nd source **`GigaDevice GD25Q16ESIGR`**), enumerating cleanly as a standard USB HID keyboard/media/macro keypad on macOS, Windows, and Linux with zero drivers.
- **Web Configurator:** Configured directly in the shared GitHub Pages **Web Configurator** (keymaps, layers, macros, and coplanar RGB sync with **OwO Terminal**).

---

## 8. OwO Terminal Firmware Specification

Target MCU: `ESP32-S3-WROOM-1-N16R8` (16 MB Flash, 8 MB Octal PSRAM; `GPIO35–37` strictly `NC`).

Core modules:
1. **Display engine:** QSPI DMA driver for `RM690B0` (600×450, 16-bit RGB565), double-buffered in PSRAM, targeting smooth 60 FPS **Avatar State** animations and crisp anti-aliased **Status Cards**.
2. **Foley audio engine (`ADR-0011` `V3`):** Non-blocking ESP32-S3 I2S DMA driver feeding `MAX98357AETE+T` (`SD_MODE` mute when idle for `0.6 µA` shutdown, 3rd `TPS2553DBVR` soft-start enabled post-USB enumeration) with a mandatory **`300 Hz` 2nd-order Butterworth HPF** and master volume control for crisp, warm **Foley Clips** and notifications.
3. **Ambient RGB engine:** Non-blocking ESP32-S3 RMT driver for the `6× SK6812MINI-E` LEDs with a hard software current cap (**≤150–200 mA**), supporting **Avatar State**-reactive modes, static/gradient colors, and **OwO Pad** / **UwU Stealth** coplanar RGB sync.
4. **5-pin `POGO_DOCK_ID` dock safety monitor (`ADR-0012`):** Periodically samples `POGO_DOCK_ID_ADC` with debounced 3-state window discrimination (`> 2.8 V` undocked → OFF; `< 0.5 V` dead short / paperclip / Wooting bezel → REJECTED; `1.35–1.95 V` valid OwO Pad → asserts `POGO_DOCK_POWER_ENABLE = HIGH` to energize Port 4 `TPS2553DBVR` and emit `telemetry.state`).
5. **Wire Protocol handler:** Runs over ESP32-S3 native USB CDC (`Port 2`) with framed commands, checksums/framing resilience, and structured acknowledgements.
6. **Asset & config storage:** Dedicated LittleFS/SPIFFS asset partition for custom avatars, animations, and short `.wav` **Foley Clips**, plus NVS for user preferences (AMOLED brightness, Foley volume/mute, RGB mode/brightness, default idle state) and optional Wi-Fi credentials (radio stays off unless explicitly configured).
7. **Factory Wipe routine:** Single command erases NVS user config, Wi-Fi credentials, and user asset partition, restoring stock gift-ready **Avatar States**, **Foley Clips**, and **Ambient RGB** defaults, then reboots cleanly.
8. **Explicit non-goals:** Firmware MUST NOT host a Wi-Fi captive portal or embedded HTTP web server.

---

## 9. Open Wire Protocol

**OwO Terminal** exposes a clean, documented, hackable serial protocol over USB CDC so both official tooling and community scripts can control it.

Required v1 command capabilities:
- `device.info` / `device.ping`: Firmware version, hardware rev (`S1-Audio V3`), storage free space, active **Avatar State**, brightness, volume, RGB state.
- `avatar.set`: Switch active **Avatar State** (e.g., `idle`, `thinking`, `working`, `happy`, `alert`, `sleeping`) with optional mood parameters, duration, or paired **Foley Clip**.
- `anim.play`: Trigger a one-shot animation or custom uploaded sprite/loop.
- `foley.play`: Play a built-in or user-uploaded `.wav` **Foley Clip** through the `300 Hz` HPF I2S audio pipeline (with optional gain override and mute respect).
- `card.show` / `card.clear`: Render structured **Status Cards** (title, body lines, progress bar, accent color, monospace terminal snippet).
- `frame.push`: Stream raw/compressed framebuffers (RGB565 / RLE / QOI) for custom graphics, shaders, or community apps.
- `rgb.set`: Configure **Ambient RGB** underglow (`follow_avatar`, `breathe`, `pulse`, `solid`, `pad_sync`, `uwu_match`, `off`), RGB color/palette, animation speed, and brightness (clamped to the ≤150–200 mA current budget).
- `asset.upload` / `asset.list` / `asset.delete`: Manage custom avatar packs, animations, and `.wav` **Foley Clips** in Flash.
- `config.get` / `config.set`: AMOLED brightness, Foley master volume/mute, **Ambient RGB** defaults, default idle state, optional Wi-Fi credentials.
- `telemetry.state` *(optional configurator-subscribed event @ `20–30 Hz`; `0` overhead when disconnected)*: Lightweight state frames streaming live dock/undock (`ADR-0012` 5-pin `POGO_DOCK_ID` ADC) state, active RGB/AMOLED/audio state, and extensible fields for future `v2` articulated **`OwO Arm`** body telemetry to the Web Configurator 3D Digital Twin.
- `system.factory_wipe`: Execute full **Factory Wipe**.

Exact binary/COBS framing and schema will be finalized during firmware prototyping and documented in `docs/PROTOCOL.md`.

---

## 10. Hardware UI (`owo ui hardware` & GitHub Pages Fallback)

- **Primary macOS surface (`owo ui hardware`):** On Apple Silicon macOS, primary configuration runs through `owo ui hardware` (`terminal` and `pad` routes) hosted inside the One Master UI shell (`OwO Mux` `WKWebView` over `owo-ui://` or hardened loopback fallback) and backed by `libexec/owo-hw-broker`.
- **Static Web Configurator fallback (GitHub Pages):** Modeled after Wooting's no-install browser experience, the static web application hosted on **GitHub Pages** (built from `host/web/`) serves as the public interactive demo and non-Mac browser recovery fallback.
- **Transport:** Native `owo-hw-broker` IPC on macOS (`owo ui hardware`); browser **WebSerial API** (for **OwO Terminal**) and **Vial WebHID** (for **OwO Pad**) in Chromium-based browsers for the static fallback.
- **No on-device web server:** Zero captive portal, zero on-device HTML/JS serving on either **OwO Terminal** or **OwO Pad**.
- **Embedded Real-Time 3D Digital Twin (Three.js, 60 FPS):** Interactive 3D viewer of the active OwO hardware (`OwO Terminal S1-Audio V3` + `OwO Pad`, plus future `v2` `OwO Arm` bodies) embedded directly inside the live configuration workspace:
  - **Config → Twin & Hardware:** Live RGB **Diffuser Rim** color/mode edits, AMOLED **Avatar State** / **Status Card** previews, **Foley Clip** auditioning, brightness/volume sliders, and **OwO Pad** keymap tests update both the connected hardware (WebSerial / Vial WebHID) and the 3D model simultaneously.
  - **Hardware → Twin (Live State Telemetry):** Physical **OwO Pad** key presses depress the corresponding 3D XDA keycap, magnetic dock/undock (`ADR-0012` `POGO_DOCK_ID` ADC event) animates **OwO Pad** snapping/detaching in 3D, and future `v2` articulated bodies mirror live joint telemetry over `telemetry.state` frames.
  - **Offline Preview Mode:** Visitors on GitHub Pages can orbit and preview live configurations on the 3D Digital Twin before plugging in USB-C.
- **OwO Terminal capabilities:**
  - Live preview and customization of **Avatar States**, **Status Card** themes, **Foley Clips** (upload/audition/master volume), and **Ambient RGB** underglow.
  - Upload and manage custom avatar packs/sprites; adjust AMOLED brightness and underglow brightness cap.
  - Optional Wi-Fi configuration (disabled by default).
  - Air-gapped local `.bin` firmware flashing over the `CP2102N` **Unbrickable Auto-Reset** port using `esptool-js` (zero runtime outbound network fetches; strict `connect-src 'none'` CSP and self-hosted `< 30 kB` OFL-1.1 webfonts).
  - One-click **Factory Wipe** (clears user data/Wi-Fi and restores stock defaults for re-gifting).
- **OwO Pad capabilities:**
  - Instant keymap, layer, and macro editing with live press preview via Vial WebHID.
  - Underglow/per-key RGB presets and one-click coplanar RGB light-bar sync with **OwO Terminal**.
  - Firmware update and factory default reset over USB (docked via **Magnetic Pogo Dock** or detached via rear USB-C).

---

## 11. One Master CLI, UI & MCP Architecture

- **Purpose:** Lets both humans and any MCP-compatible coding agent (Claude Code, Antigravity, Codex CLI, OpenCode, Cursor, Windsurf, Zed, Goose, or plain stdio callers) control **OwO Terminal** (AMOLED **Avatar States**, **Status Cards**, **Foley Clips**, **Ambient RGB**) and **OwO Pad** (Vial keymaps and macros) through the unified [`OwO-Workshop/owo-control`](https://github.com/OwO-Workshop/owo-control) host layer with 100% agent-user action parity.
- **CLI (`owo hardware <action>`):** Schema-driven dynamic dispatch via `owod` (`abilities.get` → `command.invoke`), exposing hyphenated actions including `get-terminal-status`, `set-avatar-state`, `set-ambient-rgb`, `play-foley`, `show-status-card`, and `clear-card`.
- **UI (`owo ui hardware`):** Mounted `terminal` and `pad` panels inside the One Master UI shell (`OwO Mux` `WKWebView` over `owo-ui://` `0600` `AF_UNIX`, or hardened loopback fallback when Mux is not running).
- **MCP (`owo mcp --service hardware`):** Single zero-network stdio MCP entry point (also selectable via `owo mcp --profile hardware`) routing `owo_hardware_*` abilities to the hardware broker without a separate standalone Node.js MCP package.
- **Broker & component manifest:** Off-`$PATH` `libexec/owo-hw-broker` auto-discovers **OwO Terminal** over USB CDC Port 2 (by USB VID/PID and **Wire Protocol** handshake) and **OwO Pad** over Vial HID with graceful no-op/error reporting when unplugged. Drop-in discovery, UI bundle mounting, policy tier, and Tier-2 purge metadata are declared in `share/owo/components/hardware.json`.
- **Policy & Trust Boundary (`~/.config/owo/mcp-policy.toml`):** `hardware` defaults to `allow` (full agent-user parity across display, audio, RGB, `espflash`, `system_factory_wipe`, and Vial EEPROM writes: `vial_set_keymap`, `vial_set_macro_buffer`, `vial_reset_eeprom`) unless explicitly restricted via opt-in `prompt-user` (Micro-Approval Cards in `owo ui approve`) or `deny` in `~/.config/owo/mcp-policy.toml`. Physical confirm tokens (`ESPFLASH`, `FACTORY_WIPE`, `RESET_EEPROM`) and `RULE-036` secret filtering remain enforced.
- **State streaming (`state.watch` 6-state aggregator):** `owod`'s `state.watch` stream aggregates ecosystem activity into the canonical 6-state model (`idle`, `thinking`, `working`, `happy`, `alert`, `sleeping`) to keep **OwO Terminal** **Avatar States** and `owo ui hardware` live status badges synchronized.

---

## 12. Toolchain, Fabrication & Open-Source Deliverables

- **100% FOSS ECAD / MCAD / Visuals (`ADR-0014`):** Zero-cloud, offline-reproducible native Apple Silicon (`arm64`) hardware toolchain targeting **PCBWay** turnkey fabrication:
  - **MCAD:** `build123d` (`Apache-2.0`, OpenCASCADE `OCP` via `uv` in `hardware/pyproject.toml`) + automated `cairosvg` 2D CNC `.pdf` drawings (+ optional FreeCAD viewer).
  - **ECAD:** **KiCad 10** (`GPLv3+`, headless `kicad-cli` ERC/DRC/Jobset/STEP, custom library `hardware/ecad/libraries/OwO-Custom-Parts.kicad_sym` + `OwO-Custom-Parts.pretty/`).
  - **Visuals / BVH / Digital Twin:** **Blender 5.2.1 LTS** (`arm64` Metal GPU, read-only consumer via `cad_import_bridge.py`).
- **Committed hardware artifacts (`hardware/`):**
  - Native FOSS sources: parametric `build123d` `.py` modules (`hardware/mcad/`) and plain-text KiCad 10 projects (`.kicad_pro`, `.kicad_sch`, `.kicad_pcb`, `.kicad_dru`, `.kicad_jobset`) for both **OwO Terminal `S1-Audio (V3)`** and **`2×1` OwO Pad**
  - Interchange & Digital Twin formats: `.step` assemblies/parts, 2D CNC & schematic `.pdf`s, `.obj` bridge meshes, and Three.js `.glb` Digital Twins
  - Turnkey PCBWay manufacturing pack: RS-274X Gerbers, Excellon drill files, centroid/CPL, BOM CSV, CNC/MJF drawings & Black & Gold finish specs (see `.claude/skills/pcbway-package/`)
  - Verified component datasheets: `hardware/datasheets/`
- **Repository layout:** `hardware/`, `firmware/`, `host/`, `scripts/`, `share/`, `docs/`.
- **Licensing:**
  - Hardware (`hardware/`): **CERN-OHL-P-2.0** (`LICENSE-HARDWARE`)
  - Software, firmware, host tooling (`firmware/`, `host/`): **Apache-2.0** (`LICENSE`); compiled OwO Pad QMK/Vial `.uf2` binaries carry the GPLv2 / `GPL-2.0-or-later` notice in `firmware/owo-pad/NOTICE-GPLv2.md`
