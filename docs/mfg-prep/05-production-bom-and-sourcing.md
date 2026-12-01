# 05 — Production BOM Audit, MPN Verification & Sourcing Strategy (`OwO Terminal S1` + `OwO Pad`)

- **Scope:** Locked v1 hardware family per [`ADR-0010`](../adr/0010-speakerless-s1-pure-02-slim-wedge.md) (`OwO Terminal S1` `78.0 × 58.0 × 47.0 mm` speakerless cyberdeck wedge + `2×1` `OwO Pad` `78.0 × 40.0 × 20.0 mm` smooth-top companion keypad, coplanar `Z = 4.5–6.7 mm` RGB light bar).
- **Target Fab/Assembly:** **PCBWay Turnkey** (4-layer ENIG PCBA for `70.0 × 48.0 mm` Terminal PCB and `72.0 × 34.5 mm` Pad PCB; 3-axis CNC 6061-T6 / C36000 Brass / Smoked PC or early MJF PA12) + **Direct Snap-In Kit** (AMOLED bare glass, switches, keycaps, magnets, adhesives, fasteners).
- **Audit Baseline:** Cross-checked against [`hardware/BOM.md`](../../hardware/BOM.md), [`docs/SPEC.md`](../SPEC.md), [`docs/research/rm690b0-amoled.md`](../research/rm690b0-amoled.md), [`docs/research/owo-pad-architecture.md`](../research/owo-pad-architecture.md), and live Tier-1 distributor/datasheet specifications.

---

## Executive Audit Summary & Critical MPN/Design Gaps Caught

### Consolidated SKU Count (Both Boards Combined)

| BOM Domain | `OwO Terminal S1` Unique Lines | `OwO Pad` Unique Lines | Shared Across Both Boards | **Total Unique SKUs (Family)** |
|---|---:|---:|---:|---:|
| Active Silicon & Discrete Semiconductors | 12 | 8 | **4 shared** | **16** |
| Board-Mounted Connectors | 3 | 3 | **1 shared** | **5** |
| Consolidated `0603` Resistors | 10 | 7 | **5 shared** | **12** |
| Consolidated `0603` Capacitors | 6 | 4 | **4 shared** | **6** |
| Crystals (`SMD-3225`) & Power Inductor | 2 | 1 | 0 | **3** |
| **PCBA Subtotal (PCBWay Turnkey)** | **33** | **23** | **14 shared** | **42 unique PCBA SKUs** |
| Non-PCBA Mechanical, Enclosure & Snap-In Kit | 11 | 10 | 7 shared | **14 unique Non-PCBA SKUs** |
| **Grand Total Hardware Family** | **44** | **33** | **21 shared** | **56 unique SKUs** |

> **Cross-board consolidation win:** Sharing **14 PCBA SKUs** across Terminal + Pad (`TPS7A2033PDBVR`, `USBLC6-2SC6`, `SN74LV1T34DBVR`, `SK6812MINI-E`, `GCT USB4105-GF-A`, 5× `0603` resistors, and 4× `0603` capacitors) eliminates **14 duplicate procurement/feeder lines** compared to independent BOMs (`33 + 23 = 56 → 42`).

### 9 Critical MPN, Footprint & Electrical Gaps Caught During Audit (Must Resolve Before Rev-1 Freeze)

| # | Severity | Component / Subsystem | Gap Caught in Current Docs | Verified Production Fix |
|---:|:---:|---|---|---|
| **1** | **CRITICAL (Circuit Bug)** | `TI DRV5032` + `TI TPS2553DBVR` (Port 4 Dock Enable) | `DRV5032FADBZR` / `FBDBZR` are **Active-LOW** push-pull (`0 V` when magnet present, `VCC` when undocked). `TPS2553DBVR` `EN` is **Active-HIGH**. Direct connection inverts dock safety — pogo pins would be **5 V LIVE when undocked** and turn **OFF** when Pad snaps on! Also `DRV5032DU` is dual-output (4/5-pin), NOT `SOT-23-3`. | Lock **`DRV5032FADBZR`** (`SOT-23-3`, 20 Hz → ≤50 ms wake, omnipolar, push-pull). Invert via a **3rd `MMBT3904LT1G`** (already on Terminal BOM ×2 → Qty 3; **zero new SKUs!**) as an open-collector pull-down on Port 4 `TPS2553DBVR` `EN` pulled up to `USB2514B PRTPWR4` via `10 kΩ`. *(Alt: switch Port 4 alone to active-low `TPS2552DBVR`, costs +1 unique SKU.)* |
| **2** | **CRITICAL (Footprint)** | `GD25Q16ETIGR` vs `W25Q128JVSIQ` (Pad Flash) | `BOM.md` lists `GD25Q16ETIGR` (`T` = **150-mil narrow SOP-8**, 3.90 mm) with 2nd source `W25Q128JVSIQ` (`S` = **208-mil wide SOIC-8**, 5.28 mm). **They cannot share one PCB footprint.** | Switch primary MPN to **`GD25Q16ESIGR`** (`S` = **208-mil SOP-8**, Active, Tape & Reel). Now **`Winbond W25Q128JVSIQ`** and **`W25Q32JVSSIQ`** / **`W25Q64JVSSIQ`** are **100% pin-and-footprint drop-in alternates**. |
| **3** | **CRITICAL (Mechanical)** | N52 Dock Magnets (`Ø6×3 mm` vs K&J Imperial) | `BOM.md` / `ADR-0010` call for metric **`Ø6.0 × 3.0 mm`** N52 discs from K&J Magnetics. K&J's closest catalog part (`D42-N52`) is imperial `1/4" × 1/8"` = **`6.35 × 3.175 mm`** — **will not fit** a `Ø6.10 × 3.10 mm` metric CNC pocket! | Either (A) source true metric **`Ø6.0 × 3.0 mm` N52** (or `Ø8.0 × 3.0 mm`) from **McMaster-Carr / SuperMagnetMan / Apex Magnets**, OR (B) lock **K&J `D42-N52`** (`6.35 × 3.18 mm`) and mill CNC pockets to `Ø6.45 × 3.30 mm` before CAD freeze. |
| **4** | **HIGH (SMT Tape/Reel)** | `CP2102N-A02-GQFN28` & `RP2040` (`SC0914`) | `BOM.md` omits Tape & Reel suffix **`R`** on `CP2102N` (tubes trigger manual handling fees at PCBWay) and omits reel suffix **`(7)` / `(13)`** on `SC0914`. Also `GQFN24R` (`4×4 mm`) has all required `TX/RX/DTR/RTS` pins while saving 36% board area over `GQFN28R` (`5×5 mm`). | Specify **`CP2102N-A02-GQFN24R`** (`LCSC C135541`, Tape & Reel; or `CP2102N-A02-GQFN28R` `C969795` if 28-pin footprint is locked) and **`SC0914(7)`** (7" 500-pc reel / cut tape) or **`SC0914(13)`** (13" 3,400-pc reel). |
| **5** | **HIGH (Consolidation)** | Terminal USB-C MPN Unspecified | `BOM.md` lists generic `Amphenol / GCT / Würth` for Terminal's 2× USB-C ports while specifying `GCT USB4105-GF-A` on Pad. | Lock **`GCT USB4105-GF-A`** across **ALL 3 USB-C ports** (2× Terminal + 1× Pad). Note: standard `-GF-A` has `0.95 mm` shell stakes (ideal paste-in-hole on `1.6 mm` PCB with **zero underside protrusion** over brass base/foam); use `USB4105-GF-A-120` (`1.20 mm`) only if deeper hole fill is desired. |
| **6** | **HIGH (Missing MPNs)** | `MMBT3904` & `TPS562201` Power Inductor | `BOM.md` leaves both without full orderable MPNs, and specifies `≥2.5 A Isat` for a 2 A buck (tight margin under switch current limit peak). | Lock **`onsemi MMBT3904LT1G`** (`SOT-23-3`) and **`TDK SPM4020T-3R3M-LR`** (`3.3 µH`, `3.5–5.0 A Isat`, `74 mΩ`, `4.4×4.1×2.0 mm` metal-composite shielded; avoid `SRN4018-3R3M` at `2.3 A Isat`). |
| **7** | **MEDIUM (Footprint)** | `SK6812MINI-E` vs `WS2812B-2020` | `BOM.md` / `SPEC.md` write `SK6812MINI-E (or WS2812B-2020)` as if interchangeable. `SK6812MINI-E` (`3.2×2.8 mm` reverse-mount thru-hole cutout) and `WS2812B-2020` (`2.0×2.0 mm` top-firing) have **incompatible PCB footprints**. | Lock **`Opsco SK6812MINI-E`** (`LCSC C5149201`) exclusively on the PCB layout. Valid footprint-identical 2nd sources: **`Opsco SK6812MINI-EA`** or **`Worldsemi WS2812B-Mini-E`** (3228 reverse-mount). |
| **8** | **MEDIUM (EOL/Fault)** | `USB2514B-AEZG` & `TPS2553-1DBVR` Traps | Commercial `USB2514B-AEZG` is **discontinued/non-stocked** at DigiKey (only `USB2514B-AEZC` commercial and `USB2514BI-AEZG` industrial are Active). Similarly, `TPS2553-1DBVR` is **latch-off** (requires power cycle after short) vs `TPS2553DBVR` **auto-retry**. | Lock **`USB2514B-AEZC`** (2nd source **`USB2514BI-AEZG`**) and **`TPS2553DBVR`** (explicitly **NOT `-1DBVR`**) with **"No unauthorized suffix substitution"** in PCBWay BOM Remarks. |
| **9** | **MEDIUM (Passives)** | Missing `LM27762` / `TPS562201` / `CP2102N` / `RP2040` Exact Passive Consolidation | `196 kΩ` (`ELVSS`) adds a one-off resistor; `CP2102N` `VBUS` divider (`22.1k/47.5k`) adds 2 one-off resistors; `RP2040` `XOUT` needs `1.0 kΩ` damping; two different crystal `C_L` specs (`18 pF` vs `10 pF`) add an extra C0G cap SKU. | Consolidate `ELVSS` to **`200 kΩ / 100 kΩ`** (`−3.66 V`, in-spec); build `CP2102N` `VBUS` divider from already-used **`33.0 kΩ / 49.9 kΩ`** (`3.01 V` — above `2.7 V` VIH, below `3.3 V`, zero new SKUs!); unify BOTH crystals (`ABM8-24.000MHZ-B2-T` & `ABM8-12.000MHZ-B2-T`) to **`18 pF` `C_L`** sharing one **`18 pF` C0G 0603** SKU. |

---

## 1. Complete Consolidated Active-Silicon, Discrete & Connector Audit (Both Boards)

Every active IC, discrete semiconductor, and board-mounted connector across **OwO Terminal `S1`** and **OwO Pad** is audited below with exact orderable MPNs, packages, lifecycle status, distributor references, verified drop-in alternates, and PCBWay turnkey notes.

### 1.1 Active Silicon & Discrete Semiconductors (16 Unique SKUs)

| SKU | Subsystem & Role | Exact Orderable MPN (Primary) | Mfr | Package | Term Qty | Pad Qty | Pair Total | Lifecycle & Distributor Ref | Verified Pin-Compatible Drop-In 2nd Source | PCBWay Turnkey / Design Notes |
|---|---|---|---|:---:|---:|---:|---:|---|---|---|
| **A01** | Terminal MCU (16 MB Flash, 8 MB Octal PSRAM) | **`ESP32-S3-WROOM-1-N16R8`** | Espressif | SMD Module (`18×25.5 mm`) | 1 | — | 1 | **Active** (12-yr longevity); DK `1965-ESP32-S3-WROOM-1-N16R8CT-ND`, LCSC `C2913202` | `ESP32-S3-WROOM-1-N16R8` *(single-vendor module; industrial alt `ESP32-S3-WROOM-1U-N16R8` needs ext ant — do NOT sub)* | Keep `-X` PCB antenna overhang clear of GND pour facing `-X` PC Diffuser Rim. |
| **A02** | Terminal 4-Port USB 2.0 Hub | **`USB2514B-AEZC`** *(T&R: `USB2514B-AEZC-TR`)* | Microchip | `QFN-36` (`6×6 mm`, 0.5 mm) | 1 | — | 1 | **Active**; DK `USB2514B-AEZC-ND`, Mouser `886-USB2514B-AEZC` | **`USB2514BI-AEZG`** *(Industrial `-40..85 °C`, Active DK/Mouser/LCSC)* | **Never** accept discontinued commercial `USB2514B-AEZG`. Window-pane stencil on thermal EPAD. |
| **A03** | Terminal USB-UART0 Auto-Reset Bridge (Port 3) | **`CP2102N-A02-GQFN24R`** *(alt pkg: `CP2102N-A02-GQFN28R`)* | Silicon Labs | `QFN-24` (`4×4 mm`, 0.5 mm) *(or `QFN-28` `5×5 mm`)* | 1 | — | 1 | **Active**; DK `336-5888-1-ND`, Mouser `634-CP2102NA02G24R`, LCSC `C135541` (`GQFN28R`: `C969795`) | `CP2102N-A02-GQFN24` (tube/CT same footprint; non-`R` MPN) | Lock **one** footprint (`QFN-24` recommended — 36% smaller on `70×48 mm` board, has full `TX/RX/DTR/RTS`). Use `33k/49.9k` divider on `VBUS` per `AN976`. |
| **A04** | Terminal Auto-Reset (×2) + Hall Polarity Inverter (×1) | **`MMBT3904LT1G`** | onsemi | `SOT-23-3` | **3** | — | 3 | **Active**; DK `MMBT3904LT1GOSCT-ND`, LCSC `C20526` | **`Diodes Inc. MMBT3904-7-F`**, **`Nexperia PMBT3904,215`** | **Audit fix:** 3rd transistor inverts `DRV5032FADBZR` active-low output into `TPS2553DBVR` active-high `EN` with **zero new SKUs**. |
| **A05** | Terminal 5 V → 3.3 V 2 A Sync Buck | **`TPS562201DDCR`** *(CT: `DDCT`)* | TI | `SOT-23-6` (`DDC`) | 1 | — | 1 | **Active**; DK `296-43548-1-ND`, Mouser `595-TPS562201DDCR`, LCSC `C133470` | **`TI TPS562208DDCR`** *(exact pin-for-pin, forced-PWM mode — lower ripple at light load!)* | `V_REF = 0.768 V`; `R1 = 33.0 kΩ`, `R2 = 10.0 kΩ` → `3.302 V`. Pair w/ `3.3 µH` (`L-01`) + `2× 22 µF`. |
| **A06** | Terminal Port 1 & Port 4 Current-Limited 5 V Switch | **`TPS2553DBVR`** *(CT: `DBVT`)* | TI | `SOT-23-6` (`DBV`) | **2** | — | 2 | **Active**; DK `296-24815-1-ND`, Mouser `595-TPS2553DBVR`, LCSC `C141492` | **`TI TPS2553DDBVR`** *(precision variant, exact pinout)* | **Do NOT sub `-1DBVR`** (latch-off) or `TPS2552DBVR` (inverted EN). `R_ILIM = 49.9 kΩ 1%` → `505 mA` min / `~550 mA` typ. |
| **A07** | Terminal AMOLED Bipolar PMIC (`±3.6 V` `ELVDD`/`ELVSS`) | **`LM27762DSSR`** *(CT: `DSST`)* | TI | `12-WSON` (`3×2 mm`, 0.5 mm) | 1 | — | 1 | **Active**; 25k+ DK `296-45507-1-ND`, 18k+ Mouser, 39k+ LCSC `C181414` | None pin-for-pin *(deep Tier-1 stock; modular Display Sub-Block fallback is `TPS65130RGER` on rev spin)* | Runs direct off `5V_VBUS`; `200k/100k` sets `+3.60 V` / `−3.66 V`; 4× 0.3 mm GND thermal vias under EPAD. |
| **A08** | Terminal Front Dock Hall Presence Switch | **`DRV5032FADBZR`** *(CT: `DBZT`)* | TI | `SOT-23-3` (`DBZ`) | 1 | — | 1 | **Active**; 30k+ DK `296-49186-1-ND`, Mouser `595-DRV5032FADBZR`, LCSC `C2651079` | **`TI DRV5032FBDBZR`** *(5 Hz, 200 ms latency — drop-in pin-for-pin)* | **20 Hz (`FA`)** preferred over `5 Hz (FB)` for crisp ≤50 ms snap-on wake. Active-LOW omnipolar (`±4.8 mT` max Bop) → invert via `A04`. |
| **A09** | **SHARED** 300 mA Ultra-Low-Noise 3.3 V LDO | **`TPS7A2033PDBVR`** | TI | `SOT-23-5` (`DBV`) | **1** | **1** | **2** | **Active**; 7.5k+ DK, 91k+ LCSC `C2847812` | **`TI TLV75533PDBVR`** *(70k+ LCSC)*, **`TI LP5907MFX-3.3/NOPB`** *(213k+ DK)* | Terminal: isolated AMOLED `VCI`/`VDDIO` (gated by `GPIO17`). Pad: `RP2040` + flash + `TS3USB221A` `3.3 V` rail. |
| **A10** | **SHARED** Dual-Line USB 2.0 + VBUS ESD Array | **`USBLC6-2SC6`** | ST | `SOT-23-6` | **3** | **2** | **5** | **Active**; 100k+ DK `497-5235-1-ND`, Mouser, LCSC `C7519` | **`ST USBLC6-2SC6Y`** *(auto-grade exact)*, **`Nexperia IP4220CZ6,125`** *(verified pin-for-pin SOT-457)* | Terminal: Upstream USB-C + Port 1 USB-C + Port 4 Pogo. Pad: Rear USB-C + Rear Pogo Target. Place `<3 mm` from port pins. |
| **A11** | **SHARED** 3.3 V → 5 V Single-Gate RGB Level Shifter | **`SN74LV1T34DBVR`** | TI | `SOT-23-5` (`DBV`) | **1** | **1** | **2** | **Active**; 50k+ DK `296-37157-1-ND`, Mouser, LCSC `C100024` | **`TI SN74LV1T34QDBVRQ1`** *(automotive exact pin-for-pin)* | **Do NOT sub** generic `SN74LVC1G34DBVR` (standard CMOS threshold fails reliable 3.3 V → 5 V shifting). |
| **A12** | **SHARED** Reverse-Mount Addressable RGB LED | **`SK6812MINI-E`** | Opsco | `SMD 3228` Reverse-Mt (`3.2×2.8 mm`) | **6** | **6** | **12** | **Active**; 500k+ LCSC `C5149201` *(PCBWay turnkey standard)* | **`Opsco SK6812MINI-EA`**, **`Worldsemi WS2812B-Mini-E`** *(same 3228 cutout; NOT `WS2812B-2020`)* | Requires `3.5 × 2.9 mm` PCB milling cutout on Layer 46. Flag reverse-mount Pin-1 chamfer explicitly in Assembly PDF. |
| **A13** | Pad Dual-Core Cortex-M0+ MCU (QMK + Vial) | **`SC0914(7)`** *(bulk: `SC0914(13)`)* | Raspberry Pi | `QFN-56` (`7×7 mm`, 0.4 mm) | — | 1 | 1 | **Active**; 10k+ DK `2648-SC0914(7)CT-ND`, Mouser `764-SC09147`, 50k–83k+ LCSC `C2040` | None *(single-source MCU; 10+ yr Raspberry Pi silicon commitment)* | Unbrickable ROM UF2 bootloader. Include unpopulated `BOOTSEL` + `GND` bench pads. |
| **A14** | Pad 16 Mbit (2 MB) QSPI NOR Flash | **`GD25Q16ESIGR`** *(208-mil!)* | GigaDevice | `SOP-8` (**208-mil wide**) | — | 1 | 1 | **Active**; DK/Mouser/LCSC stocked *(replaces 150-mil `ETIGR` to match Winbond 2nd source)* | **`Winbond W25Q128JVSIQ`** *(49k–122k+ DK)*, **`W25Q32JVSSIQ`**, **`W25Q64JVSSIQ`** *(all 208-mil SOIC-8)* | **Audit fix:** Locking 208-mil SOP-8 makes GigaDevice & Winbond Active SKUs 100% drop-in interchangeable (`w25q080` boot2). |
| **A15** | Pad 2.5 A Priority Power Mux w/ True RCB | **`TPS2116DRLR`** | TI | `SOT-583` (`8-pin`, 0.5 mm) | — | 1 | 1 | **Active**; 32k–44k DK `296-TPS2116DRLRCT-ND`, 55k+ LCSC `C2982907` | None exact pin-for-pin *(deep Tier-1 TI stock across all channels)* | `VIN1` = USB-C (priority via `330k/100k` `PR1` = `4.30 V`), `VIN2` = Pogo (fallback). Guarantees `0 V` back-feed on exposed pogo targets. |
| **A16** | Pad 1.1 GHz USB 2.0 1:2 Data Switch | **`TS3USB221ARSER`** | TI | `UQFN-10` (`2.0×1.5 mm`, 0.4 mm) | — | 1 | 1 | **Active**; 14.8k DK `296-30295-1-ND`, 97.3k LCSC `C139543` | None in UQFN-10 *(gull-wing layout alt if preferred: **`onsemi FSUSB42MUX`** `MSOP-10`, 52k+ DK — different footprint)* | **Never** specify `TS3USB221DRCR` (0-stock). Driven directly by `TPS2116` `ST` (`10 kΩ` pull-up to `3.3 V`). |

### 1.2 Board-Mounted Connectors (5 Unique SKUs)

| SKU | Subsystem & Role | Exact Orderable MPN (Primary) | Mfr | Package / Mount | Term Qty | Pad Qty | Pair Total | Lifecycle & Stock | Verified 2nd Source / Alternate | PCBWay PCBA & Mechanical Notes |
|---|---|---|---|:---:|---:|---:|---:|---|---|---|
| **C01** | **SHARED** 16-Pin USB 2.0 Type-C Receptacle | **`USB4105-GF-A`** *(alt deeper stake: `USB4105-GF-A-120`)* | GCT | 16-pin SMT + 4× TH shield stakes (`0.95 mm`) | **2** | **1** | **3** | **Active**; 40k–80k+ DK `2073-USB4105-GF-ACT-ND`, Mouser, LCSC | Amphenol `10155435` / `12401832E402A` *(verify shell-slot CAD before subbing — NOT blindly drop-in)* | **Consolidated across BOTH boards!** `0.95 mm` stakes reflow cleanly via Paste-in-Hole on `1.6 mm` PCB with **zero underside pin protrusion**. |
| **C02** | Terminal 45-Pin AMOLED FPC ZIF Receptacle | **`FH35C-45S-0.3SHW(50)`** *(alt reel: `(99)`)* | Hirose | 45-pos `0.3 mm` staggered, back-flip, `0.9 mm` H | 1 | — | 1 | **Active**; ~2k+ DK `HFV145CT-ND`, Mouser, TME *(sparse LCSC → PCBWay sources from DK/Mouser)* | **`Molex 502598-4591`** (`1.15 mm` H, DK/Mouser — verify pad diff; lock 1 footprint per rev) | Mandatory **ENIG 2U"** finish + reduced stencil aperture (`~80%`) + gang solder-mask window per `.claude/skills/pcbway-package/`. |
| **C03** | Terminal Front 4-Pin Magnetic Pogo Header | **`829-22-004-20-001101`** | Mill-Max | 4-pos `2.54 mm` R/A THT spring pins (`1.40 mm` stroke) | 1 | — | 1 | **Active**; DK `ED90350-ND`, Mouser `575-8292200420001101` *(~`$6.20` @ 10–25, `~$4.70` @ 100)* | `EDAC 686L0421350120E` *(different footprint — design backup only)* | **THT selective/hand solder** at PCBWay (flag as `THT` in BOM; omit from SMT CPL). 2 A cont / 3 A peak, 20 µ" gold, 1M cycles. |
| **C04** | Pad Rear 4-Pin Flat Pogo Target Strip | **`399-10-104-10-008000`** | Mill-Max | 4-pos `2.54 mm` R/A THT flat gold targets | — | 1 | 1 | **Active**; DK/Mouser stocked *(~`$1.75` @ 10–25, `~$1.35` @ 100)* | Flush **ENIG PCB edge target pads** *(cost-down option saving `~$1.35–$1.75`, requires rear daughterboard/edge-castellation)* | **THT selective/hand solder** at PCBWay. Direct mating pair to `C03`; 10 µ" gold over 100 µ" nickel. |
| **C05** | Pad 5-Pin MX Hot-Swap Switch Sockets | **`CPG151101S11`** *(LCSC black: `CPG151101S11-16`)* | Kailh | SMD 5-pin MX hot-swap (Bottom side) | — | **3** | 3 | **Active**; 100k+ LCSC `C2803347` (`~$0.025–$0.05`/ea) | **`Gateron GTMX-HS`** *(exact MX hot-swap footprint)* | Mount on **Bottom** side (`SK6812MINI-E` + `CPG151101S11` + ICs all on **Bottom** keeps Pad **100% single-sided SMT**!). |

---

## 2. Passive Consolidation Plan (`0603` Standard — Minimal Feeder Setup)

All resistors and capacitors across **both boards** are aggressively consolidated into **18 standard `0603` R/C values** plus **3 timing/magnetic parts** (**21 passive/timing SKUs total**; **9 shared across both boards**). Every `0603` part is a generic Yageo/Murata/Samsung commodity reel held in PCBWay/LCSC local warehouse stock (zero DigiKey sourcing delay, near-zero feeder friction).

### 2.1 Consolidated `0603` Resistors (12 Unique SKUs — 5 Shared)

| SKU | Value & Spec (`0603`, 1/10 W, ±1%) | Reference Tier-1 MPN (Yageo / LCSC) | Term Qty | Pad Qty | Pair Total | Exact Circuit Usage & Consolidation Rationale |
|---|---|---|---:|---:|---:|---|
| **R01** | **`10.0 kΩ` ±1%** | `RC0603FR-0710KL` *(LCSC `C25804`)* | **16** | **6** | **22** | **SHARED:** Terminal (`ESP32-S3 EN`/strapping, `USB2514B` pull-ups/downs, `TPS562201 R2`, `DISP_RST`/`IM1`/`DISP_VDD_EN`/`DISP_EL_EN`, `3× MMBT3904` base/PU, `SN74LV1T34` PD); Pad (`RP2040 RUN`/`CS#`, `TPS2116 ST` PU, `SN74LV1T34` PD). |
| **R02** | **`5.10 kΩ` ±1%** | `RC0603FR-075K1L` *(LCSC `C23186`)* | **4** | **2** | **6** | **SHARED:** Mandatory USB-C `CC1`/`CC2` 5 V sink pulldowns (2× Terminal USB-C + 1× Pad USB-C). |
| **R03** | **`33.0 Ω` ±1%** | `RC0603FR-0733RL` *(LCSC `C23140`)* | **7** | — | 7 | Terminal only: AMOLED QSPI `CLK`, `CS`, `D0–D3`, and `DISP_RST` series damping (`RM690B0` 3.5 ns edge-rate control). |
| **R04** | **`27.4 Ω` ±1%** | `RC0603FR-0727R4L` *(LCSC `C22966`)* | — | **2** | 2 | Pad only: Official `RP2040` USB `DP`/`DM` series termination resistors per Raspberry Pi hardware guide. |
| **R05** | **`220 Ω` ±1%** | `RC0603FR-07220RL` *(LCSC `C22962`)* | **1** | **1** | **2** | **SHARED:** `SN74LV1T34DBVR` → first `SK6812MINI-E` `DIN` series ESD/ringing damping on both boards. |
| **R06** | **`1.00 kΩ` ±1%** | `RC0603FR-071KL` *(LCSC `C21190`)* | **2** | **2** | **4** | **SHARED:** Pad (`RP2040 XOUT` crystal damping + `BOOTSEL` isolation); Terminal (`CP2102N` `UART0 TX/RX` series anti-backpower protection). |
| **R07** | **`12.0 kΩ` ±1%** | `RC0603FR-0712KL` *(LCSC `C22790`)* | **1** | — | 1 | Terminal only: Mandatory `USB2514B` `RBIAS` (Pin 35) ±1% precision transceiver bias resistor. |
| **R08** | **`33.0 kΩ` ±1%** | `RC0603FR-0733KL` *(LCSC `C22980`)* | **2** | — | 2 | Terminal only: `TPS562201` `R1` (`0.768 × (1 + 33/10) = 3.302 V`) **+ consolidated** as top leg of `CP2102N VBUS` divider (`33k/49.9k` → `3.01 V`). |
| **R09** | **`49.9 kΩ` ±1%** | `RC0603FR-0749K9L` *(LCSC `C23183`)* | **3** | — | 3 | Terminal only: `2× TPS2553DBVR` `R_ILIM` (`I_OS_min = 25.23/49.9 = 505 mA`, `I_OS_typ ≈ 550 mA`) **+ consolidated** as bottom leg of `CP2102N VBUS` divider. |
| **R10** | **`100 kΩ` ±1%** | `RC0603FR-07100KL` *(LCSC `C25803`)* | **4** | **1** | **5** | **SHARED:** Terminal (`LM27762` `R_P2` & `R_N2` bottom feedback + `USB2514B VBUS_DET`/`CFG`); Pad (`TPS2116 PR1` bottom feedback). |
| **R11** | **`200 kΩ` ±1%** | `RC0603FR-07200KL` *(LCSC `C25811`)* | **2** | — | 2 | Terminal only: `LM27762` `R_P1` (`+3.60 V`) **+ consolidated** `R_N1` (`−3.66 V`, eliminates one-off `196 kΩ` SKU while staying inside `−3.6 V ±0.2 V` AMOLED spec). |
| **R12** | **`330 kΩ` ±1%** | `RC0603FR-07330KL` *(LCSC `C23003`)* | — | **1** | 1 | Pad only: `TPS2116` `PR1` top divider with `100 kΩ` (`1.0 × (1 + 330/100) = 4.30 V` exact USB-C priority switchover). |

### 2.2 Consolidated `0603` Capacitors (6 Unique SKUs — 4 Shared)

| SKU | Value & Spec (`0603`) | Reference Tier-1 MPN (Murata / Samsung) | Term Qty | Pad Qty | Pair Total | Exact Circuit Usage & Consolidation Rationale |
|---|---|---|---:|---:|---:|---|
| **C01** | **`100 nF` 25 V X7R ±10%** | `GRM188R71E104KA01D` *(alt: `CL10B104KA8NNNC`)* | **22** | **16** | **38** | **SHARED:** Universal IC VDD decoupling, `6× SK6812MINI-E` per board, `TPS562201 VBST` bootstrap cap, AMOLED FPC pin decoupling. |
| **C02** | **`1.0 µF` 25 V X7R ±10%** | `GRM188R71E105KA12D` *(alt: `CL10B105KA8NNNC`)* | **7** | **4** | **11** | **SHARED:** Terminal (`LM27762 C_FLY`, `TPS7A2033` in, `CP2102N` `VDD`/`VREGIN`, `ESP32-S3 EN` delay, `USB2514B CRFILT`/`PLLFILT`); Pad (`RP2040 VREG_VOUT`/`VREG_IN`, `TPS7A2033` in). |
| **C03** | **`2.2 µF` 16 V X7R ±10%** | `GRM188R71C225KE15D` *(alt: `CL10B225KO8NNNC`)* | **1** | — | 1 | Terminal only: `LM27762` `C_CP` negative charge-pump reservoir (datasheet-specified `2.2 µF`). *(Optional ultra-lean cut: `2× 1.0 µF` parallel drops capacitor SKUs to 5.)* |
| **C04** | **`10 µF` 16 V X5R ±10%** | `GRM188R61C106KAALD` *(alt: `CL10A106MO8NQNC`)* | **10** | **5** | **15** | **SHARED:** Terminal (`5V_VBUS` bulk, `TPS562201 VIN`, `LM27762 VIN`/`OUT+`/`OUT-`, `TPS7A2033` out, `ESP32-S3 3V3`, Port 1 & Port 4 bulk); Pad (`TPS2116 VIN1`/`VIN2`/`VOUT` USB inrush-compliant `≤10 µF`, `TPS7A2033` out, RGB bulk). |
| **C05** | **`22 µF` 10 V X5R ±20%** | `GRM188R61A226ME15D` *(alt: `CL10A226MP8NUNE`)* | **2** | — | 2 | Terminal only: `2× 22 µF` `TPS562201` D-CAP2 3.3 V buck output capacitance (`44 µF` nominal → `~26 µF` effective under 3.3 V DC bias, squarely in TI's `20–68 µF` stable band). |
| **C06** | **`18 pF` 50 V C0G/NP0 ±5%** | `GRM1885C1H180JA01D` *(alt: `CL10C180JB8NNNC`)* | **2** | **2** | **4** | **SHARED:** Crystal load caps for **BOTH** `24 MHz` (`USB2514B`) and `12 MHz` (`RP2040`) crystals once both use `18 pF` `C_L` `ABM8` siblings! *(If Pad keeps `ABM8-272-T3` `10 pF` `C_L`, swap Pad caps to `15 pF` C0G.)* |

### 2.3 Crystals & Power Inductor (3 Unique SKUs)

| SKU | Description | Exact Orderable MPN | Mfr | Package | Term Qty | Pad Qty | Verified 2nd Source | Notes |
|---|---|---|---|---|---:|---:|---|---|
| **X01** | `24.000 MHz` Crystal (±20 ppm, `18 pF`, 50 Ω ESR) | **`ABM8-24.000MHZ-B2-T`** | Abracon | `SMD-3225` (4-pad) | 1 | — | **`NDK NX3225SA-24.000M-STD-CSR-1`** | `USB2514B` master clock; matches Microchip EVB `18 pF` load cap design (`C06`). |
| **X02** | `12.000 MHz` Crystal (±20 ppm, `18 pF`, 100 Ω ESR) | **`ABM8-12.000MHZ-B2-T`** *(Pico exact alt: `ABM8-272-T3` `10 pF`)* | Abracon | `SMD-3225` (4-pad) | — | 1 | **`NDK NX3225SA-12.000M-STD-CSR-1`** | Same `3225` footprint & `18 pF` `C_L` as `X01` so **both boards share `18 pF` (`C06`)**. Pair w/ `1.0 kΩ` (`R06`) on `RP2040 XOUT`. |
| **L01** | `3.3 µH` Shielded Power Inductor (`3.5–5.0 A Isat`, `74 mΩ`) | **`SPM4020T-3R3M-LR`** | TDK | `4.4 × 4.1 × 2.0 mm` | 1 | — | **`Würth 74438356033`**, **`Bourns SRP4020TA-3R3M`** | Metal-composite core for `TPS562201` (zero audible whine, high `Isat` headroom vs 2 A buck peak). |

> **Passives Placement Tally:** `OwO Terminal S1` = ~86 passive placements across **18** `0603`+timing SKUs; `OwO Pad` = ~43 passive placements across **12** `0603`+timing SKUs. Total combined passive cost is `~$1.80–$2.35/pair` @ qty 15 (`~$1.15–$1.50/pair` @ qty 100), keeping feeder setup overhead minimal.

---

## 3. Non-PCBA Procurement Split (PCBWay Mechanical vs. Direct Snap-In Kit)

Never route commodity snap-in parts (AMOLED panels, mechanical switches, keycaps, magnets, adhesives, screws) through PCBWay PCBA turnkey — PCBWay applies sourcing markups and delays PCBA dispatch waiting on third-party parcels. Split cleanly into **two parallel workstreams**:

### 3.1 Stream A — PCBWay CNC Machining / 3D Printing Portal (6 Custom Mechanical Parts)

| SKU | Part | Qty/Pair | EVT Proto (Qty 5) Process | Gift / Scale (Qty 15 / 100) Process & Finish | Lead Time |
|---|---|---:|---|---|---|
| **M01** | `OwO Terminal S1` Main Shell (`78×58×47 mm`) | 1 | **MJF `HP PA12`** Dyed Black (w/ heat-set bosses) | **CNC `6061-T6` Alu**, `#120–#150` Bead Blast + **Type II Matte-Black Anodize** | MJF: 4–6 d / CNC: 8–14 d |
| **M02** | `OwO Terminal S1` Weighted Base (`3.5 mm` skirt + ballast) | 1 | MJF `PA12` or laser-cut `304` SS flat test plate | **CNC `C36000` Brass**, `#120` Bead Blast + **Matte Clear Lacquer** *(prevents tarnish)* | CNC: 8–14 d |
| **M03** | `OwO Terminal S1` Diffuser Rim (`76.8×56.8×2.2 mm`) | 1 | **SLA** Translucent Resin dyed smoky grey | **CNC Polycarbonate (`PC`)** left **as-machined frosted** + smoky-grey tint | SLA: 3–5 d / CNC: 7–10 d |
| **M04** | `OwO Pad` Top Shell (`78×40×20 mm`) | 1 | **MJF `HP PA12`** Dyed Black | **CNC `6061-T6` Alu**, `#120–#150` Bead Blast + **Type II Matte-Black Anodize** *(batch w/ M01 for exact color match!)* | MJF: 4–6 d / CNC: 8–14 d |
| **M05** | `OwO Pad` Weighted Base (`3.5 mm` skirt, `Z = 1.0–4.5 mm`) | 1 | MJF `PA12` or FR-4 test base | **CNC `C36000` Brass**, `#120` Bead Blast + **Matte Clear Lacquer** *(batch w/ M02!)* | CNC: 8–14 d |
| **M06** | `OwO Pad` Diffuser Rim (`76.8×38.8×2.2 mm`) | 1 | **SLA** Translucent Resin dyed smoky grey | **CNC Polycarbonate (`PC`)** as-machined frosted + smoky-grey tint *(batch w/ M03!)* | SLA: 3–5 d / CNC: 7–10 d |

> **Anodizing Lot Rule:** Always place **`M01` + `M04`** (Alu shells), **`M02` + `M05`** (Brass bases), and **`M03` + `M06`** (Smoky PC rims) in the **exact same PCBWay CNC order** with a 2D drawing note: *"Anodize/finish Terminal & Pad shells in identical tank batch for zero shade delta across docked seam."* Also order the **`1.5 mm` Matte-Black FR-4 `OwO Pad` Switch Plate** (`M07`, 0-layer bare PCB cutout) alongside the Pad PCB order (`~$0.40–$0.80/ea`).

### 3.2 Stream B — Direct Snap-In Kit Procurement (Vendors, SKUs, Pricing & Lead Times)

| SKU | Item | Exact Spec / Vendor Part Number | Primary Vendor & URL | Backup Vendor | Est. Unit Cost (Qty 5 / 15 / 100) | Lead Time | Procurement Rules & Spares |
|---|---|---|---|---|---:|---|---|
| **K01** | **2.41" Bare AMOLED Panel** (`600×450`, `RM690B0`, 45-pin non-touch) | **`BOE B024JMV-N50-6DP0`** / **`Good Display GDOJ024C45`** | **Good Display** (`good-display.com`) or **Panox Display** (`panoxdisplay.com` / Alibaba direct RFQ) | **DisplayModule** `DMKTO0240R4CA` (`displaymodule.com`, urgent 1–2 pc bench); **Densitron** `DMA024QZHXNT0-1A` (`densitron.com`, 100+ OEM) | `$29` / `$24` / `$17` | 1–3 wks (DHL Express) | **Order +20% lot spares** (+2 at qty 5, +3 at qty 15, +10 at qty 100) from **one glass lot** for matched white point. Confirm bare non-touch 45-pin mechanical CAD drawing before PO. |
| **K02** | **Stock MX Switches** (3/unit) | **`TTC Silent Bluish White V2`** (`42 g` act, `3.5 mm`, clear PC top, factory lubed) | **Milktooth** (`milktooth.com`), **Thock King** (`thockking.com`), **Delta Key Co.** (`deltakeyco.com`) | **`Gazzew Boba U4 62g RGB Clear Top`** (`ringerkeys.com` / `rndkbd.com` — MUST be RGB Clear Top!) | `$2.10` / `$2.10` / `$1.65` *(per 3-sw set)* | 3–7 d (US) / 2 wks (bulk) | Sold in 10-packs (`$4.25–$5.90/10`); order 20 pcs (EVT), 50 pcs (Gift), 310 pcs (Scale) for +5% spares. |
| **K03** | **Matte-Black XDA PBT Keycaps** (3/unit) | **1U Blank Matte-Black Thick PBT, XDA Profile** (`~1.4 mm` wall, `28.2 mm` installed height) | **YMDK** (`ymdkey.com` — Black Blank XDA PBT set ~$24/120+ keys) or **Flashquark** (`flashquark.com`) | **AliExpress / Alibaba OEM** bulk 1U blank matte-black XDA PBT bags (`~$0.30–$0.35/cap` @ 300+ pcs) | `$3.40` *(amort. 1 set)* / `$1.80` / `$1.05` *(per 3-cap set)* | 1–2 wks | For Qty 5 & Qty 15, **one or two 120–142 key blank XDA sets** yield 60–90+ identical 1U R1–R4 uniform caps (XDA is uniform height across all rows!) for `$24–$48` total! |
| **K04** | **Keyed Dock N52 Magnets** (4/pair: 2× Term + 2× Pad) | **Metric Option (CAD baseline):** `Ø6.0 × 3.0 mm` N52 Ni-Cu-Ni *(or `Ø8.0 × 3.0 mm` N52 heavy upgrade)*<br>**Imperial Option:** **K&J `D42-N52`** (`1/4"×1/8"` = `6.35×3.18 mm`) or **`D52-N52`** (`5/16"×1/8"` = `7.94×3.18 mm`) | **Metric:** **McMaster-Carr** (`mcmaster.com`, metric N52 discs) / **SuperMagnetMan** (`supermagnetman.com`)<br>**Imperial:** **K&J Magnetics** (`kjmagnetics.com`, `D42-N52` `$0.52` @ 1–49 / `$0.49` @ 100+) | **Apex Magnets** (`apexmagnets.com`) | `$2.20` / `$1.50` / `$0.90` *(per 4-magnet pair)* | 2–5 d (US) | **LOCK METRIC vs IMPERIAL BEFORE CNC CUT!** Opposite-pole keyed (`X = ±16.5 mm`: Term `N`-L/`S`-R, Pad `S`-L/`N`-R). Mark North pole w/ Sharpie before gluing! |
| **K05** | **Ferromagnetic Backing Plates / Flux Shunts** (4/pair) | `Ø6.0 × 0.8 mm` (or `Ø8.0 × 0.8 mm`) **`1018` Carbon Steel / `430` Ferritic SS Shim Discs** *(K&J imperial match: `SD41` `1/4"×1/16"` steel disc)* | **McMaster-Carr** (`mcmaster.com`, `430` SS / low-carbon steel shim discs) or **K&J Magnetics** (`kjmagnetics.com/steel-discs`) | SendCutSend (`sendcutsend.com`) laser-cut `1008` steel shims (100+ qty) | `$0.60` / `$0.40` / `$0.20` *(per 4-disc pair)* | 2–5 d (US) | Bond behind each N52 magnet inside CNC pocket; redirects rear flux forward (+15–25% snap pull force) and shields internal PCB/Hall geometry. |
| **K06** | **Magnet Structural Adhesive** | **`3M Scotch-Weld DP420`** (2-part toughened epoxy, Black/Off-White, 50 mL Duo-Pak) **OR** **`Loctite 380` Black Max** (rubber-toughened CA, 20 g bottle) | **McMaster-Carr** (`mcmaster.com`) / **DigiKey** (`digikey.com`) / **Grainger** | **Uline** / **RS Components** | Consumable lot (`$35–$55` covers 50–100+ units) | 2–4 d (US) | **`3M DP420`** wins for CNC alu-to-magnet impact/peel strength & 20-min open time (needs EPX gun + nozzles); **`Loctite 380`** wins for fast 90 s EVT bench fixturing (no dispenser gun). Degrease anodized pockets w/ IPA first! |
| **K07** | **AMOLED Flush Bezel Tape + Backing Foam** | **`3M 9495LE`** (`0.17 mm` 300LSE PET double-coated tape — primary for display bezel) or **`3M 467MP`** (`0.06 mm` ultra-thin transfer tape) + `0.5 mm` **Rogers PORON `4701-30`** backing pad | **McMaster-Carr** (`mcmaster.com`) / **DigiKey** (`3M 9495LE` sheets) / **JBC Technologies** (die-cut @ qty 100) | **Uline** / **3M Industrial Distributors** | `$0.50` / `$0.35` / `$0.20` *(after `$18` sheet)* | 2–5 d (US) | `3M 9495LE` (`0.17 mm`) bonds strongly to matte-black Type II anodize and glass with zero creep; laser-cut or knife-cut `1.0 mm` perimeter frame; PORON pad cushions rear glass against thermal stress. |
| **K08** | **Fasteners & Standoffs** | **Black-Oxide / Black-Zinc `18-8` SS Torx Flat/Socket Head Screws** (`M2×4`, `M2×6`, `M2.5×6`, `M2.5×8`, `T6`/`T8` drive) + `M2`/`M2.5` brass PCB standoffs *(EVT MJF adds `M2.5` brass heat-set inserts)* | **McMaster-Carr** (`mcmaster.com`, Metric Black-Oxide 18-8 SS Torx Flat-Head) | **Accu** (`accu.co.uk`) / **Bolt Depot** / **Fastenal** | `$1.50` / `$1.20` / `$0.75` *(per pair)* | 1–3 d (US) | Standardize on **only 2 thread sizes** across both enclosures (`M2` PCB/Pad, `M2.5` Base-to-Shell) so assembly uses two Torx drivers (`T6` + `T8`) and minimal fastener SKUs. |
| **K09** | **Recessed Silicone Desk Pads & Pad Acoustic Foams** | **`1.0 mm` Matte-Black Silicone Sheet (50A–60A)** pre-laminated w/ **`3M 300LSE` / `9495LE`** PSA (die-cut/laser-cut to Terminal + Pad base recesses) + `1.5–2.0 mm` **PORON `4701-30`** Pad plate/case foam | **McMaster-Carr** (silicone + 3M PSA sheets for Qty 5–15, laser/plot-cut) / **PCBWay / Shenzhen die-cut house** (Qty 100 steel-rule die) | **SendCutSend** / **Custom Gasket Mfg** | `$2.50` / `$2.50` / `$1.60` *(per pair)* | 3–7 d (US) / 10 d (die-cut) | Strictly **`1.0 mm` installed height (`Z = 0.0–1.0 mm`)** on BOTH Terminal and Pad so the coplanar `Z = 4.5–6.7 mm` RGB light bar stays laser-level across the seam! |

---

## 4. 3-Tier Production Budget Table (Zero-Surprise Landed Economics)

Every tier below reconciles **pure unit BOM** (matching [`hardware/BOM.md`](../../hardware/BOM.md) at Qty 15 and Qty 100) alongside **real-world PCBWay NRE, stencils, THT labor, CNC setup/fixtures, AMOLED lot spares, adhesives/consumables, and DHL Express international freight**.

### 4.1 3-Tier Unit BOM & All-In Landed Cost Breakdown (`OwO Terminal S1` + `OwO Pad` Docked Pair)

| Cost Line Item | **Tier 1: EVT Proto (Qty 5 Pairs)**<br>*(MJF PA12 Shells + SLA Rims)* | **Tier 2: Gift Run (Qty 15 Pairs)**<br>*(CNC 6061 Alu + C360 Brass + PC)* | **Tier 3: Volume Scale (Qty 100 Pairs)**<br>*(CNC 6061 Alu + C360 Brass + PC)* | Notes & Assumptions |
|---|---:|---:|---:|---|
| **A. `OwO Terminal S1` Unit BOM (Variable)** | | | | |
| Electronics, Connectors, Pogo Dock, Magnets & Passives | `$30.50` | `$26.37` | `$21.20` | Qty 5 reflects small-lot IC/Mill-Max tiers + ~12% PCBWay turnkey sourcing markup |
| Display (`B024JMV-N50-6DP0` Bare AMOLED + `FH35C` FPC) | `$33.00` | `$27.00` | `$19.50` | Bare glass `$29 → $24 → $17`; `FH35C` `$4.00 → $3.00 → $2.50` |
| 4-Layer ENIG PCB Fab + SMT Labor (`70.0 × 48.0 mm`) | `$11.00` | `$9.50` | `$6.00` | 90 Ω USB diff impedance, matte-black soldermask, 2U" ENIG |
| Enclosure, Diffuser Rim, Base, Silicone Foot & Hardware | `$22.00` | `$40.80` | `$32.90` | Tier 1: MJF PA12 `$12` + SLA PC `$4` + test base `$4` + misc `$2`; Tier 2/3: CNC Alu+Brass+PC per `BOM.md` |
| **Subtotal — `OwO Terminal S1` Pure Unit BOM** | **`$96.50`** | **`$103.67`** | **`$79.60`** | Matches `hardware/BOM.md` (`$103.67` / `~$79.60`) exactly |
| **B. `OwO Pad` Unit BOM (Variable)** | | | | |
| Electronics, Connectors, Pogo Target, Magnets & Passives | `$12.50` | `$9.40` | `$6.36` | Shared MPNs (`TPS7A2033`, `USBLC6`, `SN74LV1T34`, `SK6812`, `USB4105`, `0603` R/C) |
| Stock Switches (`3× TTC Silent BW V2`) + XDA PBT Caps | `$5.50` | `$3.90` | `$2.70` | Tier 1 amortizes 1× blank XDA keycap set; Tier 2/3 bulk switches & caps |
| 4-Layer ENIG PCB + `1.5 mm` FR-4 Switch Plate + SMT | `$9.00` | `$5.50` | `$3.20` | Single-sided bottom SMT (`72.0 × 34.5 mm`) |
| Enclosure, Diffuser Rim, Brass Base, Foams & Hardware | `$14.50` | `$25.20` | `$18.15` | Tier 1: MJF PA12 `$7` + SLA `$3` + test base `$3` + misc `$1.50`; Tier 2/3: CNC Alu+Brass+PC per `BOM.md` |
| **Subtotal — `OwO Pad` Pure Unit BOM** | **`$41.50`** | **`$44.00`** | **`$30.41`** | Matches `hardware/BOM.md` (`$44.00` / `$30.41`) exactly |
| **C. Combined Pair Pure Unit BOM (`Terminal + Pad`)** | **`$138.00`** | **`$147.67`** | **`$110.01`** | Variable BOM before NRE, spares, consumables & freight |
| **D. Fixed Batch NRE, Setup, Spares & Freight (Batch Total)** | | | | |
| PCBWay PCBA Setup, Framed Stencils & THT Hand-Solder (`2` boards) | `$140.00` | `$160.00` | `$180.00` | SMT programming/feeder setup + 2× stencils + `Mill-Max 829/399` & USB-C THT labor |
| PCBWay CNC CAM Setup, Soft Jaws & Anodize Lot Fee (`6` parts) | `$0.00` *(MJF/SLA)* | `$150.00` | `$180.00` | 3-axis fixtures & matched matte-black anodize tank batch (Terminal + Pad together) |
| Bare AMOLED Lot Spares (`+2` / `+3` / `+10` panels) | `$58.00` | `$72.00` | `$170.00` | Mandatory insurance against FPC crease / glass crack during hand assembly |
| Bench Consumables & Minimum-Order Hardware Packs | `$75.00` | `$65.00` | `$120.00` | `3M DP420`/`Loctite 380`, `3M 9495LE` sheets, PORON sheets, McMaster Torx/backing-disc packs |
| International Courier / Air Freight (DHL Express + US Shipping) | `$115.00` | `$210.00` | `$650.00` | Tier 2 CNC batch weighs ~9 kg (Alu + Brass); Tier 3 weighs ~60 kg air freight |
| **Total Batch Fixed Overhead (NRE + Spares + Freight)** | **`$388.00`** | **`$657.00`** | **`$1,300.00`** | Amortized per pair: **`+$77.60`** (Qty 5) / **`+$43.80`** (Qty 15) / **`+$13.00`** (Qty 100) |
| **E. TRUE ALL-IN CASH OUTLAY & LANDED UNIT COST** | | | | |
| **Total Batch Cash Required (Pre-Tariff)** | **`$1,078.00`** | **`$2,872.05`** | **`$12,301.00`** | Exact total PO outlay across PCBWay + AMOLED + US snap-in vendors |
| **All-In Landed Cost per Docked Pair (`Terminal + Pad`)** | **`$215.60`** | **`$191.47`** | **`$123.01`** | Pure BOM + amortized NRE, spares, consumables & DHL freight |
| *Est. Standalone `OwO Terminal S1` Landed Share (~68%)* | *`~$146.60`* | *`~$132.15`* | *`~$88.25`* | Useful if gifting Terminal-only for existing `Wooting UwU Stealth` owners |
| *Est. Standalone `OwO Pad` Landed Share (~32%)* | *`~$69.00`* | *`~$59.32`* | *`~$34.76`* | Competitive with retail `$55–$60` Wooting UwU Stealth despite CNC Alu + Brass! |

### 4.2 Hidden Budget Risks & Cash-Flow Reality Checks (Zero Surprises)

1. **US Import Duties / Tariffs & DHL Brokerage (NOT included in Pre-Tariff Total above):**
   - Shipments of China-origin CNC aluminum/brass enclosures and populated PCBAs into the US are subject to Section 301 / reciprocal tariffs + DHL customs brokerage (`~$17–$30/entry`).
   - **Budget buffer:** Add **`+15% to +25%`** on the PCBWay invoice portion (`~$120–$170` on Tier 1 EVT, **`~$320–$520`** on Tier 2 Gift Run, **`~$1,400–$2,300`** on Tier 3 Scale) — bringing true **doorstep-delivered US cash outlay** for the **Qty 15 Gift Run** to **`~$3,200–$3,400`** (`~$213–$226/pair`).
2. **PCBWay Component Overage & DigiKey Consignment Strategy:**
   - PCBWay adds ~2–5% passive overage (pennies) and ~10–15% procurement markup on Western-only parts (`Hirose FH35C-45S-0.3SHW(50)`, `Mill-Max 829-22-004-20-001101`, `Mill-Max 399-10-104-10-008000`).
   - **Best-practice split:** Let PCBWay turnkey-source **all SMT silicon + `0603` passives + `SK6812MINI-E` + `CPG151101S11` + `GCT USB4105-GF-A`**, and compare PCBWay's audited quote on `FH35C` + `Mill-Max 829/399` against ordering `Mill-Max` yourself from DigiKey/Mouser (if soldering the 2× 4-pin THT pogo headers in-house during EVT, you save ~$40–$60 in THT setup + markup AND guarantee exact vertical alignment against the MJF/CNC shell jig!).
3. **Pre-PCB Firmware Dev Board (One-Time Sunk Cost, Outside Production Tiers):**
   - `1× Waveshare ESP32-S3-Touch-AMOLED-2.41` (**SKU `30563`** bare `~$55` or **SKU `30589`** enclosed `~$65` shipped) for immediate `#9` firmware bring-up prior to Tier 1 EVT PCBA spend.
4. **Recommended Order Sequencing (Cash-Safe Gatekeeping):**
   - **Gate 1 (Week 1 — `~$1,080`):** Execute **Tier 1 EVT (Qty 5)** with **MJF PA12 shells + SLA rims + 4-layer ENIG PCBAs** first. Validate `DRV5032` + `MMBT3904` + `TPS2553` dock switching, `LM27762` `±3.6 V` AMOLED bring-up, `USB2514B` 4-port enumeration, `TPS2116` + `TS3USB221A` Pad hot-handoff, and metric vs. imperial magnet pocket clearance before risking `$1,500+` on CNC aluminum/brass.
   - **Gate 2 (Week 4 — `~$2,870 + tariff`):** Once EVT passes 100% electrical + mechanical fit, release **Tier 2 Gift Run (Qty 15)** CNC 6061/C36000/PC + production PCBA in one unified matched-anodize lot.
