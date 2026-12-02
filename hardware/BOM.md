# OwO Terminal & OwO Pad — v1 Locked Bill of Materials (`ADR-0011` `V3` + `ADR-0012` 5-Pin Pogo)

Locked **`v1` `OwO Terminal S1-Audio (V3)`** (`78.0 × 67.0 × 50.0 mm`, rear-firing factory-sealed `Same Sky CES-693118-34L200` `300 Hz` speaker, 5-pin resistive `POGO_DOCK_ID` Magnetic Pogo Dock, zero external buttons/dial/tally LEDs) unit BOM: **`$113.43` USD** at small-batch gift-run quantities (**qty 10–25**), scaling down to **`$86.50` USD** at **qty 100** — per [`ADR-0011`](../docs/adr/0011-v3-rear-audio-s1-and-p0-hardware-locks.md) & [`ADR-0012`](../docs/adr/0012-5pin-resistive-pogo-dock-id.md) (`+$1.14` / `+$0.90` over `ADR-0011` `$112.29` / `$85.60` for upgrading to 5-pin `Mill-Max 829-22-005` net of removing `DRV5032FADBZR` & 3rd `MMBT3904LT1G`; still **`~$15/unit` cheaper than legacy `ADR-0009` (`$128.24`)**). Complete matching **`2×1` Smooth-Top `OwO Pad`** (`78.0 × 40.0 × 20.0 mm`) unit BOM is **`$44.36`** (`qty 10–25`) / **`$30.72`** (`qty 100`) (`+$0.29` / `+$0.24` vs `ADR-0011` for 5-pin `Mill-Max 399-10-105` net of removing the `Ø4×2` trigger magnet), bringing the **Complete Docked Pair** to **`$157.79`** (`qty 10–25`) / **`$117.22`** (`qty 100`).

All electronic components adhere to the **Tier-1 BOM Policy** and are audited against official datasheets and live distributor stock in [`hardware/datasheets/README.md`](./datasheets/README.md): minimal unique parts (`3× TPS2553DBVR`, `3× USBLC6-2SC6`, `2× MMBT3904LT1G`, `3× GCT USB4105-GF-A`; zero Hall IC or new passive SKUs for `POGO_DOCK_ID`), standard packages (`0603`/`0805` passives, `SOIC`/`QFN`/`WSON`/`SOT-23` ICs), and Tier-1 vendors (`Espressif`, `Microchip`, `TI`, `Silicon Labs`, `Analog Devices`, `Same Sky`, `ST`, `Hirose`, `Mill-Max`, `GCT`, `TDK`, `Cherry`) stockable 3+ years out.

## 1. OwO Terminal `S1-Audio (V3)` Production Unit BOM (`78.0 × 67.0 × 50.0 mm` — Single Motherboard + Rear Audio + Enclosure)

| Subsystem | Part / Description (Verified Orderable MPN) | Manufacturer | Package | Qty | Est. Unit ($) *(Qty 10–25)* | Est. Ext. ($) *(Qty 10–25)* | Sourcing & Longevity Notes |
|---|---|---|---|---:|---:|---:|---|
| **MCU** | `ESP32-S3-WROOM-1-N16R8` (16 MB Flash, 8 MB Octal PSRAM, Wi-Fi/BLE) | Espressif | SMD Module | 1 | 4.50 | 4.50 | 12-yr Espressif longevity; `GPIO35–37` strictly `NC`; `-X` `9.5×23 mm` ant keepout |
| **USB Hub** | `USB2514B-AEZC` 4-port USB 2.0 Hub Controller | Microchip | QFN-36 | 1 | 2.60 | 2.60 | Active Tier-1 hub (2nd src `USB2514BI-AEZG`; NEVER EOL `-AEZG`); `CFG_SEL=00`, `NON_REM=00`, `4× 10k OCS_N` |
| **USB Hub** | `ABM8-24.000MHZ-B2-T` 24.000 MHz Crystal (±20 ppm, `CL = 18 pF`) | Abracon | SMD-3225 | 1 | 0.35 | 0.35 | Active DK/Mouser stocked; **`27 pF C0G`** external load caps (`CL = 18 pF` per Microchip `DS00001692E` p. 44 — NOT `18 pF`) |
| **Auto-Reset** | `CP2102N-A02-GQFN24R` USB-to-UART Bridge (Tape & Reel) | Silicon Labs | QFN-24 (`4×4`) | 1 | 1.85 | 1.85 | Active T&R; mandatory `VBUS` divider (`33.0k/49.9k` or `22.1k/47.5k`) + `VREGIN=VDD=3V3_SYS` |
| **Auto-Reset** | `MMBT3904LT1G` NPN Transistors (2× Auto-Reset) | onsemi | SOT-23-3 | 2 | 0.06 | 0.12 | `CP2102N` `DTR`/`RTS` auto-reset (`3rd` Hall inverter eliminated per `ADR-0012`) |
| **Power** | `TPS562201DDCR` 5V→3.3V 2A Synchronous Buck | Texas Instruments | SOT-23-6 | 1 | 0.75 | 0.75 | High-stock TI buck; pin-compatible forced-PWM alt `TPS562208DDCR` |
| **Power** | `SPM4020T-3R3M-LR` 3.3 µH Shielded Power Inductor (`Isat 5.0 A / Itemp 3.5 A`) | TDK | SMD `4.4×4.1×2.0` | 1 | 0.45 | 0.45 | Metal-composite shielded (`2.0 mm` max H); 2nd source `Bourns SRP4020TA-3R3M` (`Isat 4.0 A / Irms 3.5 A`, `2.2 mm` max H) |
| **Power** | `TPS2553DBVR` Current-Limited 5V Switch (Port 1 + Port 4 + Audio Soft-Start) | Texas Instruments | SOT-23-6 | 3 | 0.85 | 2.55 | Shared MPN ×3: Port 1 rear USB-C, Port 4 pogo dock, & `MAX98357A` soft-start (`≤10 µF` VBUS compliant; NOT `-1DBVR`) |
| **ESD** | `USBLC6-2SC6` Dual-Line USB 2.0 ESD Protection | STMicroelectronics | SOT-23-6 | 3 | 0.35 | 1.05 | Host upstream USB-C + Port 1 rear USB-C + Port 4 front Magnetic Pogo Dock; shared MPN |
| **Rear Audio Amp** | `MAX98357AETE+T` Filterless I2S Class-D Amp (Tape & Reel) | Analog Devices | TQFN-16 (`3×3`) | 1 | 1.75 | 1.75 | `28,800+` DK/Mouser stock (`+T` T&R, NOT tray `+`); `0 Ω` `R_GAIN` → `6 dB` (`1.61 W` `0%` clip); `300 Hz` FW HPF |
| **Rear Audio Conn/Caps** | `SM02B-GHS-TB` 2-Pin R/A Header + `GHR-02V-S` Plug + `2× 22 µF 10V 0805` X5R MLCC | JST / Murata | SMT R/A + `0805` | 1 set | 0.63 | 0.63 | `4.25 mm` mated H (`Z = 13.15 mm`, `+1.35 mm` below speaker); replaces legacy tall `470 µF` electrolytic can |
| **Rear Audio Speaker** | `CES-693118-34L200` Factory-Sealed Pre-Enclosed Speaker (`69.6×31.0×17.9 mm`) | Same Sky | Pre-Enclosed `4 Ω` | 1 | 3.82 | 3.82 | `F0 = 300 Hz`, `3 W/4 W`, PU+Paper cone, `83 dB @ 1W/0.5m`; Mouser `179-CES69311834L200` (`718` in stock, `$3.63–$4.01`) |
| **Speaker Gasket** | `1.0 mm` Die-Cut Closed-Cell Poron/EPDM Perimeter Gasket + VHB | Rogers / 3M | Die-Cut Frame | 1 | 0.45 | 0.45 | Seals speaker face directly to rear micro-dot grille — zero DIY chamber, zero shell O-rings, zero polyfill |
| **Display Rails** | `LM27762DSSR` Bipolar Charge Pump + LDOs (`±3.6 V` `ELVDD`/`ELVSS`) | Texas Instruments | 12-WSON (`3×2`) | 1 | 1.71 | 1.71 | Inductorless `5 V → ±3.6 V` (`±250 mA`); `25k+` DK / `39k+` LCSC (`$1.39` @ qty 100) |
| **Display Rails** | `TPS7A2033PDBVR` Ultra-Low-Noise 3.3V LDO (`VCI` / `VDDIO`) | Texas Instruments | SOT-23-5 | 1 | 0.35 | 0.35 | Clean isolated 3.3 V rail; drop-in alt `TLV75533PDBVR` / `LP5907MFX-3.3/NOPB` |
| **Ambient RGB** | `SK6812MINI-E` Reverse-Mount Addressable RGB LEDs | Opsco | SMD `3228` Rev-Mt | 6 | 0.07 | 0.42 | `500k+` LCSC `C5149201`; aligned to coplanar `Z = 4.5–6.7 mm` Diffuser Rim; capped `≤150–200 mA` |
| **Ambient RGB** | `SN74LV1T34DBVR` Single-Gate 3.3V→5V Level Shifter | Texas Instruments | SOT-23-5 | 1 | 0.18 | 0.18 | Tier-1 TI shifter for clean 5V data margin on ESP32-S3 RMT GPIO (do NOT sub `LVC1G34`) |
| **Display Panel** | `B024JMV-N50-6DP0` 2.41" 600×450 (4:3) `RM690B0` Bare AMOLED | BOE *(2nd src: American Bright `AB-J240-A800R`)* | Rigid Bare Glass | 1 | 24.00 | 24.00 | Non-touch bare panel (`$20–$28` @ 10–25; `$14–$20` @ 100); Mouser-stocked 2nd source `AB-J240-A800R` (`~20+` stock); order +20% spares |
| **Display FPC** | `FH35C-45S-0.3SHW(50)` 45-Pin 0.3 mm ZIF Back-Flip Connector | Hirose Electric | SMT `0.9 mm` H | 1 | 3.00 | 3.00 | `~2k+` DK/Mouser stocked; mandatory **ENIG `2U"`** + `0.10 mm` stencil; 2nd src `Molex 502598-4591` |
| **Connectors** | `USB4105-GF-A` 16-Pin USB 2.0 Type-C Receptacles | GCT | SMD/TH Hybrid | 2 | 0.75 | 1.50 | Unified across ALL 3 USB-C ports (`2×` Term `X = ±14.0, Z = 10.5 mm` + `1×` Pad); `40k–80k+` DK |
| **Connectors** | Front 5-Pin Magnetic Pogo Dock (`829-22-005-20-001101` 2.54 mm R/A Spring Header, `12.70 mm` W) | Mill-Max | 5-Pin R/A THT | 1 | 7.75 | 7.75 | Co-lowered direct-solder at **`Z_pogo = 10.17 mm`** contact centerline (`8.90 mm` PCB top + `1.27 mm` `.050"` plunger center; `11.44 mm` insulator top; `5V`, `D-`, `D+`, `GND`, `POGO_DOCK_ID`; zero riser PCBs); requires **`2× Ø1.45 mm` min (`Ø1.50 mm` nom) NPTH alignment holes** (`3.76 mm` forward of Pins 1 & 5) + `Ø0.84 mm` min PTH drills; tail tip `Z = 5.67 mm` clears local brass pocket (`Z ≤ 4.20 mm`) by **`+1.47 mm`**; `ADR-0012` replaces 4-pin + `DRV5032FADBZR` |
| **Dock Magnets** | `Ø8.0 × 3.0 mm` Metric N52 Magnets (`2×`) + `1.00 mm` Ni-Plated `1018` Steel Bolted L-Keeper | McMaster / Laser | Captive Blind | 1 set | 0.75 | 0.75 | Captive behind `0.50 ± 0.05 mm` solid Al skin (`X = ±16.50, Z = 14.80 mm`) + `2× M2×4` + `3M DP420` Black; zero pop-out! |
| **Passives** | Consolidated `0603` Resistors & MLCC Capacitors (~56 pcs) | Yageo / Murata | 0603 | 1 lot | 1.50 | 1.50 | Includes `33 Ω` QSPI, `27 pF C0G` (`24 MHz` XTAL), `33k/49.9k` CP2102N VBUS divider, `200k/100k` LM27762, `9.1 µF` nom unswitched VBUS, and `ADR-0012` `POGO_DOCK_ID` shared `10 kΩ` / `100 nF` RC + `POGO_DOCK_POWER_ENABLE` `10 kΩ` PD (0 new SKUs) |
| **PCB + PCBA** | 4-Layer **Matte Black LPI + ENIG `2U"` + White Silkscreen** FR-4 Single Motherboard (`70.0 × 48.0 × 1.6 mm`, `Z = 7.30–8.90`) + SMT | PCBWay | Custom PCB | 1 | 9.50 | 9.50 | Amortized at 10–25 unit batch (`$6.00` @ qty 100); `0.10 mm` stencil; `90 Ω` USB diff impedance; optional DRC-safe exposed-ENIG gold branding accents |
| **Enclosure** | Main Shell (`S1-Audio V3` `78.0×67.0×50.0 mm`): CNC `6061-T6` Alu, Bead-Blasted Matte-Black Anodized | PCBWay CNC | Custom CNC | 1 | 25.60 | 25.60 | `+$1.10` vs `S1` for `+9D/+3H` billet + rear micro-dot grille (`1.5 mm` web), Path B AMOLED pocket (`0.83 ± 0.03 mm`); early proto MJF PA12 |
| **Diffuser Rim** | Coplanar Smoky-Translucent Polycarbonate Diffuser Rim (`Z = 4.5–6.7 mm`, `76.8×65.8 mm`) | PCBWay CNC / SLA | Custom PC | 1 | 1.50 | 1.50 | `2.2 mm` high, `0.60 mm` inset; `0.00 mm` nominal (`±0.079–0.097 mm` RSS) coplanar step w/ `OwO Pad` |
| **Weighted Base** | Weighted Base (`3.5 mm` Exterior Skirt + Internal Ballast w/ RF & Pogo Pockets): CNC `C36000` Brass | PCBWay CNC | Custom CNC | 1 | 11.30 | 11.30 | `Z = 1.0–4.5 mm` skirt; milled `-X` `14.4×28 mm` RF pocket (`Z ≤ 3.5 mm`) + `829` tail pocket (`Z ≤ 4.20 mm`) |
| **Desk Pad** | Custom Recessed Matte-Black Silicone Foot Pad w/ 3M Adhesive (`1.0 mm` gap) | PCBWay / Die-Cut | Custom | 1 | 2.00 | 2.00 | Flush-mounted into Weighted Base (`Z = 0.0–1.0 mm`); hides bottom Torx fasteners |
| **Hardware/Misc** | Path B `0.45 mm` Poron display backing, `3M 9495LE`, `3M DP420`, brass standoffs, M2/M2.5 SS Torx | McMaster / 3M | Assorted | 1 lot | 1.50 | 1.50 | Zero DIY chamber gaskets, O-rings, or polyfill (`~7–9 min/unit` zero-solder build) |

### Cost Summary: OwO Terminal `S1-Audio (V3)` Small-Batch (Qty 10–25) vs. Volume Target (Qty 100)

| Category | Qty 10–25 Est. ($) | Qty 10–25 Share | Qty 100 Target ($) | Notes on Scale Delta |
|---|---:|---:|---:|---|
| Electronics, Connectors, Audio Amp/Header & Passives | 30.76 | 27.1% | 24.33 | `ADR-0012` 5-pin `829-22-005` (`+$1.55`/`+$1.18`) net of removed `DRV5032FADBZR` (`-$0.35`/`-$0.25`) & 3rd `MMBT3904LT1G` (`-$0.06`/`-$0.03`) |
| Rear-Firing Factory-Sealed Speaker (`CES-693118` + `1.0 mm` Poron Gasket) | 4.27 | 3.8% | 3.07 | `Same Sky CES-693118-34L200` (`$3.82` → `$2.80`) + die-cut Poron/EPDM gasket (`$0.45` → `$0.27`) |
| Display (`B024JMV-N50-6DP0` / `AB-J240-A800R` + `FH35C` FPC) | 27.00 | 23.8% | 19.50 | Bare panel `$24.00 → $17.00` (+20% spares ordered at batch level); `FH35C` `$3.00 → $2.50` |
| PCB Fabrication & Turnkey PCBA (`70.0 × 48.0 mm`, 4L **Matte Black LPI + ENIG `2U"` + White Silk**) | 9.50 | 8.4% | 6.00 | Same `70×48 mm` 4-layer Matte Black + ENIG `2U"` board; stencil & pick-and-place amortized over 100 pcs |
| CNC Aluminum Shell (`V3` + Grille), Diffuser Rim, Weighted Base & Mechanics | 41.90 | 36.9% | 33.60 | `+$1.10` (`+$0.70` @ 100) over `S1` for `78×67×50 mm` billet + rear micro-dot grille op; zero DIY O-rings |
| **Total Estimated Unit BOM (`OwO Terminal S1-Audio V3`)** | **$113.43** | **100.0%** | **$86.50** | **`+$1.14` / `+$0.90` vs `ADR-0011` (`$112.29`/`$85.60`); `~$15/unit` cheaper than legacy `ADR-0009` (`$128.24`)!** |

> **Prototype & Sourcing Notes:**
> - **Audio & 5-pin pogo efficiency vs. `ADR-0010` (`$103.67` / `$79.60`):** Adding warm `300 Hz` rear-firing factory-sealed audio (`+$8.62` / `+$6.00`) plus `ADR-0012` 5-pin resistive `POGO_DOCK_ID` (`+$1.14` / `+$0.90`) brings total Terminal BOM to **`$113.43` / `$86.50`** while eliminating `DRV5032FADBZR`, the 3rd `MMBT3904LT1G`, and all DIY acoustic chamber risk.
> - **Early mechanical prototypes:** Use **MJF `HP PA12` black nylon** (`~$10–$14/shell`) to validate Path B AMOLED pocket flushness, `CES-693118` rear speaker fit, coplanar `Z = 4.5–6.7 mm` **Diffuser Rim** light distribution, captive `Ø8×3 mm` magnets, and co-lowered `Z_pogo = 10.17 mm` (`11.44 mm` insulator top) alignment before locking CNC 6061 tooling.

---

## 2. OwO Pad Companion Keypad BOM (Locked `2×1` Smooth-Top `78.0 × 40.0 × 20.0 mm` — `ADR-0011` + `ADR-0012`)

`OwO Pad` (`78.0 × 40.0 × 20.0 mm`, `28.6–29.0 mm` to XDA PBT keycaps, `72.0 × 34.5 mm` 4-layer **Matte Black LPI + ENIG `2U"` + White silkscreen** PCB co-leveled at **`Z = 7.30–8.90 mm`**) pairs a `Raspberry Pi RP2040` (`SC0914(7)`) + `Abracon ABM8-272-T3` (`12.000 MHz`, `CL = 10 pF`, `50 Ω` max ESR) + `GigaDevice GD25Q16ESIGR` (208-mil SOP-8) running native **QMK + Vial WebHID** with a `TI TPS2116DRLR` priority power mux + `TI TS3USB221ARSER` USB 2.0 mux (zero back-feed between rear **5-pin `Mill-Max 399-10-105-10-008000`** flat gold targets at **`Z_pogo = 10.17 mm`** contact centerline / `11.44 mm` insulator top w/ Pin 5 `POGO_DOCK_ID` `10 kΩ` to `GND` per `ADR-0012` and shifted standalone rear USB-C at **`X = -27.5 mm, Z = 10.0 mm`**), `3× Kailh CPG151101S11` 5-pin hot-swap sockets + **`1.5 mm` Matte Black LPI + ENIG `2U"` FR-4 switch plate** (RGB clear-housing **`Cherry MX2A-G1NA`** 3-pin plate-mount tactile Brown baseline; 100% hot-swap compatible with `TTC Silent Bluish White V2` or any 3/5-pin MX switch), and **`7×` dual-side `SK6812MINI-E`** LEDs (`≤148.2 mA` cap) inside a matching bead-blasted matte-black CNC 6061 aluminum enclosure + `3.5 mm` satin-brass Weighted Base skirt + coplanar `Z = 4.5–6.7 mm` smoky PC Diffuser Rim.

| Subsystem | Part / Description (Verified Orderable MPN) | Manufacturer | Package | Qty | Est. Ext. ($) *(Qty 10–25)* | Est. Ext. ($) *(Qty 100)* | Sourcing & Longevity Notes |
|---|---|---|---|---:|---:|---:|---|
| **MCU** | `RP2040` (`SC0914(7)`) Dual Cortex-M0+ | Raspberry Pi | QFN-56 | 1 | 0.85 | 0.70 | `50k–83k+` LCSC / `10k+` DK; native Vial-QMK + UF2 ROM bootloader |
| **Flash** | `GD25Q16ESIGR` 16 Mbit (2 MB) QSPI NOR Flash (**208-mil**) | GigaDevice | SOP-8 (208-mil) | 1 | 0.75 | 0.50 | Active (`1.9k+` Mouser / `38.6k+` LCSC); 100% footprint-identical 2nd src **`Winbond W25Q128JVSIQ`** (`49k+` DK; NOT 150-mil `ETIGR`) |
| **Clock** | `ABM8-272-T3` 12.000 MHz Crystal (±30 ppm, `CL = 10 pF`, `50 Ω` max ESR) | Abracon | SMD-3225 | 1 | 0.30 | 0.20 | Raspberry Pi official RP2040 crystal (`RP2040` DS p. 211 Table 258) w/ **`15 pF C0G`** load caps + `1 kΩ` XOUT damping resistor (replaces `ABM8-12.000MHZ-B2-T` `120 Ω` ESR / `18 pF` CL) |
| **Power Mux** | `TPS2116DRLR` 2.5 A Priority Power Mux w/ RCB | Texas Instruments | SOT-583 | 1 | 0.95 | 0.55 | USB-C priority (`VIN1`), Pogo fallback (`VIN2`), zero back-feed; `32k+` DK / `55k+` LCSC |
| **USB Data Mux** | `TS3USB221ARSER` 1.1 GHz USB 2.0 1:2 Switch | Texas Instruments | UQFN-10 | 1 | 0.65 | 0.30 | Driven by `TPS2116` `ST`; `15k+` DK / `97k+` LCSC *(gull-wing alt: `FSUSB42MUX`)* |
| **3.3V LDO** | `TPS7A2033PDBVR` Ultra-Low-Noise 3.3V LDO | Texas Instruments | SOT-23-5 | 1 | 0.35 | 0.20 | Shared MPN w/ `OwO Terminal` |
| **ESD** | `USBLC6-2SC6` Dual-Line USB 2.0 ESD Protection | STMicroelectronics | SOT-23-6 | 2 | 0.70 | 0.50 | Shared MPN (rear USB-C + rear 5-pin pogo target strip `D+/D-`/`5V`) |
| **RGB Shifter** | `SN74LV1T34DBVR` 3.3V→5V Level Shifter | Texas Instruments | SOT-23-5 | 1 | 0.18 | 0.12 | Shared MPN w/ `OwO Terminal` |
| **RGB LEDs** | `SK6812MINI-E` Dual-Side Addressable RGB (`3` bot `+Z` + `4` top `-Z`) | Opsco | `3.2×2.8 mm` | **7** | **0.49** | **0.35** | Shared MPN (`3` south-facing per-key + `4` corner coplanar `Z = 4.5–6.7 mm` underglow; capped **`≤148.2 mA`**) |
| **Hot-Swap** | `CPG151101S11` 5-Pin MX Hot-Swap Sockets | Kailh | SMD | 3 | 0.15 | 0.09 | `100k+` LCSC; accepts any 3-pin or 5-pin MX switch (`+1.75 mm` above brass floor) |
| **USB-C Port** | `USB4105-GF-A` 16-Pin USB 2.0 Receptacle | GCT | SMD/TH | 1 | 0.75 | 0.55 | Shifted to **`X = -27.5 mm, Z = 10.0 mm`** (`≥2.05 mm` / `+2.12 mm` Alu web to left magnet channel); unified w/ Terminal |
| **Dock (Pad Side)** | `Mill-Max 399-10-105-10-008000` (`MM #1940` 5-Pin Flat Gold Target, `12.70 mm` W) + `2× Ø8×3` N52 + `1018` Steel L-Keeper | Mill-Max / McMaster | 2.54 mm R/A THT / Captive | 1 set | **2.79** | **2.06** | Co-lowered **`Z_pogo = 10.17 mm`** contact centerline (`8.90 mm` PCB top + `1.27 mm` `.050"` target center; `11.44 mm` insulator top; `Ø0.66 mm` PTH drills; tail tip `Z = 5.70 mm` clearing Pad `Z = 3.70 mm` pocket by `+2.00 mm`; NOT `-009000`!); Pin 5 `POGO_DOCK_ID` → shared `10 kΩ` to `GND`; captive blind `Ø8×3` at `±16.50` (`S`-L / `N`-R); `Ø4×2` Hall trigger magnet & CNC pocket eliminated (`ADR-0012`) |
| **Passives** | Consolidated `0603` R/C (~31 pcs: 5.1k, 27.4Ω, 10k incl. `POGO_DOCK_ID`, 1k XOUT, `15 pF C0G`, 330k/100k, MLCCs) | Yageo / Murata | 0603 | 1 lot | 0.85 | 0.55 | Shared values w/ `OwO Terminal` (except `15 pF C0G` for `ABM8-272-T3`; 0 new SKUs for `ADR-0012`) |
| **PCB + Plate + PCBA** | 4-Layer **Matte Black LPI + ENIG `2U"` + White Silkscreen** PCB (`72.0 × 34.5 mm`, `Z = 7.30–8.90`) + SMT + **`1.5 mm` Matte Black LPI + ENIG `2U"` FR-4 Switch Plate** | PCBWay | Custom | 1 set | 5.50 | 3.20 | Co-leveled to Terminal PCB Z-datum; Black & Gold finish across PCB & switch plate; dual-side `SK6812MINI-E` (`3` bot + `4` top) |
| **Baseline Switches** | `Cherry MX2A-G1NA` RGB Clear-Housing Tactile Brown *(Hot-Swap Alt: `TTC Silent Bluish White V2`)* | Cherry *(Alt: TTC)* | 3-Pin Plate-Mt MX (RGB) | 3 | 2.10 | 1.65 | Official Cherry MX2A Brown RGB variant (`EAN 4025112104602`, transparent top + SMD LED base window, `cherry-mx2a-brown.pdf` pp. 5–7; replaces opaque non-RGB `MX2A-G1NW`); snaps cleanly into `1.5 mm` FR-4 plate + 5-pin Kailh sockets (100% compatible w/ `TTC Silent Bluish White V2` or any 3/5-pin MX switch) |
| **Keycaps** | 1U Thick Matte-Black XDA PBT Keycaps (Blank or Subtle Legend) | OEM / KBDfans | XDA PBT | 3 | 1.80 | 1.05 | `28.6–29.0 mm` assembled cap height; matches matte-black anodized shell |
| **CNC Top Shell** | CNC `6061-T6` Aluminum (`78.0 × 40.0 × 20.0 mm`, `59.0×19.6 mm` key well), Bead-Blasted Matte-Black Anodized | PCBWay CNC | Custom CNC | 1 | 14.50 | 10.50 | Smooth flat top deck; batch-anodized w/ Terminal shell; simplified (`Ø4×2` pocket removed per `ADR-0012`); early proto MJF PA12 |
| **Weighted Base** | CNC `C36000` Satin-Brass Base Plate (`3.5 mm` Exterior Skirt, `Z = 1.0–4.5 mm`) | PCBWay CNC | Custom CNC | 1 | 7.50 | 5.50 | Low-CG desk heft; `Z = 3.70 mm` milled interior pocket (`+2.00 mm` `399` tail / `+1.75 mm` Kailh clearance) |
| **Diffuser Rim** | Coplanar Smoky-Translucent Polycarbonate Rim (`Z = 4.5–6.7 mm`, `76.8×38.8 mm`) | PCBWay CNC / SLA | Custom PC | 1 | 1.20 | 0.80 | Laser-level coplanar match w/ `OwO Terminal S1-Audio (V3)` Diffuser Rim |
| **Foams & Misc** | Poron plate/case foam, `1.0 mm` recessed silicone foot pad, `3M DP420`, M2 SS Torx screws | McMaster / Die-Cut | Assorted | 1 lot | 2.00 | 1.35 | Kills hollow ping; hides bottom fasteners |
| **Total Estimated Unit BOM (`OwO Pad`)** | | | | | **$44.36** | **$30.72** | **Exact `ADR-0011` + `ADR-0012` BOM (5-pin `399-10-105`, zero `Ø4×2` magnet, `7×` RGB, `ABM8-272-T3`, `Cherry MX2A-G1NA` RGB baseline)** |

### Combined Docked Bundle (`OwO Terminal S1-Audio V3` + `2×1` `OwO Pad`)

| Configuration | Qty 10–25 Est. ($) | Qty 100 Target ($) |
|---|---:|---:|
| **`OwO Terminal S1-Audio (V3)`** (`78.0 × 67.0 × 50.0 mm`, standalone / for Wooting UwU Stealth) | **$113.43** | **$86.50** |
| **`2×1` `OwO Pad`** (`78.0 × 40.0 × 20.0 mm`, standalone or snap-on companion) | **$44.36** | **$30.72** |
| **Complete Docked Pair (`Terminal V3` + `OwO Pad`)** | **$157.79** | **$117.22** |

---

## 3. Early Firmware Prototyping Hardware (Non-Production)

Used strictly during pre-PCB firmware, display, audio, RGB, and protocol bring-up (`#9`):

| Item | Purpose | Est. Cost ($) |
|---|---|---:|
| Waveshare `ESP32-S3-Touch-AMOLED-2.41` (SKU `30563` bare / `30589` enclosed) | Early QSPI display, PSRAM 60 FPS animation, Ambient RGB, and Wire Protocol bring-up *(ignore onboard touch)* | ~50.00–65.00 |
| `MAX98357A` breakout + `Same Sky CES-693118-34L200` sample (`Mouser 179-CES69311834L200`) | Early `300 Hz` HPF I2S DMA Foley tuning & SPL bench validation | ~10.00–12.00 |
| Wooting UwU Stealth | Backwards-compatibility mechanical fit, coplanar RGB underglow framing, and Hub Port 1 USB-C pass-through validation | (existing unit) |
